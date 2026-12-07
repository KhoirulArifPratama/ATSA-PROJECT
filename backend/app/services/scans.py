"""Layanan penyimpanan scan, statistik pengguna, dan feedback."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import MIN_CONFIDENCE
from app.labels import code_for_label, label_for_code
from app.models import (
    Level,
    ModelVersion,
    Scan,
    ScanFeedback,
    ScanPrediction,
    User,
    UserStats,
    WasteCategory,
)
from app.services.classifier import Prediction

POINTS_PER_SCAN = 10
MAX_DEVICE_ID_LENGTH = 64


def normalize_device_id(value: str | None) -> str | None:
    """Bersihkan device id. Kosong -> None (tanpa identitas)."""
    if value is None:
        return None

    text = str(value).strip()
    if not text:
        return None

    return text[:MAX_DEVICE_ID_LENGTH]


def get_user(db: Session, device_id: str) -> User | None:
    return db.query(User).filter(User.device_id == device_id).one_or_none()


def get_or_create_user(db: Session, device_id: str) -> User:
    user = get_user(db, device_id)
    if user is not None:
        return user

    user = User(device_id=device_id, name="Pengguna ATSA")
    db.add(user)

    try:
        db.flush()
    except IntegrityError:
        # Request lain membuat user yang sama lebih dulu.
        db.rollback()
        existing = get_user(db, device_id)
        if existing is None:
            raise
        return existing

    db.add(
        UserStats(
            user_id=user.id,
            total_scans=0,
            points=0,
            streak_days=0,
        )
    )
    db.flush()
    return user


def _resolve_level_id(db: Session, points: int) -> int | None:
    level = (
        db.query(Level)
        .filter(Level.min_points <= points)
        .order_by(Level.min_points.desc())
        .first()
    )
    return level.id if level else None


def _update_stats(db: Session, user_id) -> None:
    stats = db.get(UserStats, user_id)
    if stats is None:
        stats = UserStats(
            user_id=user_id,
            total_scans=0,
            points=0,
            streak_days=0,
        )
        db.add(stats)

    stats.total_scans = (stats.total_scans or 0) + 1
    stats.points = (stats.points or 0) + POINTS_PER_SCAN

    today = date.today()
    if stats.last_scan_date == today:
        pass
    elif stats.last_scan_date == today - timedelta(days=1):
        stats.streak_days = (stats.streak_days or 0) + 1
    else:
        stats.streak_days = 1
    stats.last_scan_date = today

    level_id = _resolve_level_id(db, stats.points)
    if level_id is not None:
        stats.level_id = level_id


def _active_model_version(db: Session) -> ModelVersion | None:
    return (
        db.query(ModelVersion)
        .filter(ModelVersion.is_active.is_(True))
        .order_by(ModelVersion.deployed_at.desc().nullslast())
        .first()
    )


def record_scan(
    db: Session,
    device_id: str,
    prediction: Prediction,
    latency_ms: int,
) -> tuple[UUID, WasteCategory | None]:
    """Simpan satu scan beserta prediksi top-3 dan perbarui statistik."""
    user = get_or_create_user(db, device_id)

    categories = {category.code: category for category in db.query(WasteCategory).all()}
    category = categories.get(code_for_label(prediction.label) or "")

    status = "success" if prediction.confidence >= MIN_CONFIDENCE else "low_confidence"
    model_version = _active_model_version(db)

    scan = Scan(
        user_id=user.id,
        category_id=category.id if category else None,
        model_version_id=model_version.id if model_version else None,
        confidence=Decimal(str(round(prediction.confidence, 4))),
        status=status,
        latency_ms=max(0, int(latency_ms)),
    )
    db.add(scan)
    db.flush()

    for rank, (label, score) in enumerate(prediction.scores[:3], start=1):
        predicted_category = categories.get(code_for_label(label) or "")
        if predicted_category is None:
            continue
        db.add(
            ScanPrediction(
                scan_id=scan.id,
                category_id=predicted_category.id,
                confidence=Decimal(str(round(score, 4))),
                rank=rank,
            )
        )

    _update_stats(db, user.id)

    scan_id = scan.id
    db.commit()
    return scan_id, category


def record_feedback(
    db: Session,
    device_id: str,
    scan_id: UUID,
    correct_label: str | None,
    is_correct: bool | None,
    note: str | None,
) -> ScanFeedback | None:
    """Simpan koreksi pengguna. None bila scan bukan milik perangkat ini."""
    user = get_user(db, device_id)
    scan = db.get(Scan, scan_id)
    if user is None or scan is None or scan.user_id != user.id:
        return None

    corrected_category = None
    if correct_label:
        code = code_for_label(correct_label)
        if code:
            corrected_category = (
                db.query(WasteCategory).filter(WasteCategory.code == code).first()
            )

    if is_correct is None:
        # Frontend hanya mengirim correct_label saat hasil AI salah.
        is_correct = correct_label is None

    feedback = ScanFeedback(
        scan_id=scan.id,
        is_correct=is_correct,
        corrected_category_id=None
        if is_correct
        else (corrected_category.id if corrected_category else None),
        note=note,
    )
    db.add(feedback)
    db.commit()
    return feedback


def list_history(db: Session, device_id: str, limit: int = 20) -> list[dict]:
    user = get_user(db, device_id)
    if user is None:
        return []

    scans = (
        db.query(Scan)
        .filter(Scan.user_id == user.id)
        .order_by(Scan.created_at.desc())
        .limit(limit)
        .all()
    )
    if not scans:
        return []

    codes = {category.id: category.code for category in db.query(WasteCategory).all()}

    return [
        {
            "scan_id": str(scan.id),
            "label": label_for_code(codes.get(scan.category_id)),
            "confidence": float(scan.confidence) if scan.confidence is not None else None,
            "status": scan.status,
            "created_at": scan.created_at.isoformat() if scan.created_at else None,
        }
        for scan in scans
    ]


def delete_device_data(db: Session, device_id: str) -> int:
    """Hapus scan + statistik perangkat. Mengembalikan jumlah scan terhapus."""
    user = get_user(db, device_id)
    if user is None:
        return 0

    scans = db.query(Scan).filter(Scan.user_id == user.id)
    deleted = scans.count()

    # Feedback & prediksi ikut terhapus lewat ON DELETE CASCADE.
    scans.delete(synchronize_session=False)
    db.query(UserStats).filter(UserStats.user_id == user.id).delete(
        synchronize_session=False
    )
    db.delete(user)
    db.commit()
    return int(deleted)
