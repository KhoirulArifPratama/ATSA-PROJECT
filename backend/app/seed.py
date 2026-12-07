"""Seed data awal ATSA (kategori, level, tips, versi model demo).

Jalankan dari folder backend/:

    python -m app.seed

Aman dijalankan berulang: data yang sudah ada diperbarui, bukan diduplikasi.
"""

from datetime import datetime, timezone
from decimal import Decimal

from app.core.database import SessionLocal
from app.labels import CATEGORY_DATA
from app.models import DailyTip, Level, ModelVersion, WasteCategory


# ==========================================
# 1. DATA LEVEL PENGGUNA
# ==========================================

LEVELS = [
    {"name": "Pemula Hijau", "min_points": 0},
    {"name": "Sahabat Bumi", "min_points": 100},
    {"name": "Pejuang Lingkungan", "min_points": 300},
    {"name": "Pahlawan Bumi", "min_points": 600},
    {"name": "Legenda Lingkungan", "min_points": 1000},
]


# ==========================================
# 2. DATA TIPS HARIAN
# ==========================================

DAILY_TIPS = [
    "Pisahkan sampah organik dan anorganik sebelum membuangnya.",
    "Gunakan botol minum yang dapat dipakai berulang kali.",
    "Kurangi penggunaan kantong plastik sekali pakai.",
    "Bersihkan kemasan plastik sebelum memasukkannya ke tempat daur ulang.",
    "Manfaatkan sisa makanan dan daun kering untuk membuat kompos.",
    "Gunakan kedua sisi kertas untuk mengurangi pemborosan.",
    "Pilah botol kaca dan kaleng agar mudah didaur ulang.",
    "Bawa tas belanja sendiri ketika pergi ke pasar.",
    "Hindari membuang baterai bekas bersama sampah rumah tangga biasa.",
    "Mulai kebiasaan memilah sampah dari rumah.",
]


# ==========================================
# 3. VERSI MODEL
# ==========================================

MODEL = {
    "name": "atsa-mobilenetv3-waste",
    "version": "1.0.0",
    "framework": "onnxruntime",
    "accuracy": Decimal("0.9479"),
}


def _category_row(data: dict) -> dict:
    """Buang 'label' (khusus frontend) sebelum masuk ke model database."""
    return {key: value for key, value in data.items() if key != "label"}


def _sync_categories(db) -> None:
    for data in CATEGORY_DATA:
        row = _category_row(data)

        existing = db.query(WasteCategory).filter_by(code=row["code"]).first()

        if existing is None and row["code"] == "B3":
            # Database lama memakai kode RESIDUAL. Ganti namanya menjadi B3
            # supaya konsisten dengan 6 kategori frontend.
            legacy = db.query(WasteCategory).filter_by(code="RESIDUAL").first()
            if legacy is not None:
                existing = legacy

        if existing is None:
            db.add(WasteCategory(**row))
            continue

        for key, value in row.items():
            setattr(existing, key, value)

    # Bila B3 dan RESIDUAL sama-sama ada, nonaktifkan yang lama.
    legacy = db.query(WasteCategory).filter_by(code="RESIDUAL").first()
    if legacy is not None:
        legacy.is_active = False


def _sync_levels(db) -> None:
    for data in LEVELS:
        existing = db.query(Level).filter_by(min_points=data["min_points"]).first()
        if existing is None:
            db.add(Level(**data))
        else:
            existing.name = data["name"]


def _sync_tips(db) -> None:
    for content in DAILY_TIPS:
        existing = db.query(DailyTip).filter_by(content=content).first()
        if existing is None:
            db.add(DailyTip(content=content, is_active=True))
        else:
            existing.is_active = True


def _sync_model_version(db) -> None:
    existing = (
        db.query(ModelVersion)
        .filter_by(name=MODEL["name"], version=MODEL["version"])
        .first()
    )
    if existing is None:
        existing = ModelVersion(
            **MODEL,
            is_active=True,
            deployed_at=datetime.now(timezone.utc),
        )
        db.add(existing)
        db.flush()
    else:
        existing.framework = MODEL["framework"]
        existing.accuracy = MODEL["accuracy"]
        existing.is_active = True
        if existing.deployed_at is None:
            existing.deployed_at = datetime.now(timezone.utc)

    # Hanya satu versi model yang aktif.
    (
        db.query(ModelVersion)
        .filter(ModelVersion.id != existing.id)
        .update({"is_active": False})
    )


def seed_database() -> dict:
    """Seed seluruh data awal dan kembalikan jumlah baris tiap tabel."""
    db = SessionLocal()
    try:
        _sync_categories(db)
        _sync_levels(db)
        _sync_tips(db)
        _sync_model_version(db)
        db.commit()

        return {
            "categories": db.query(WasteCategory).filter_by(is_active=True).count(),
            "levels": db.query(Level).count(),
            "daily_tips": db.query(DailyTip).filter_by(is_active=True).count(),
            "model_versions": db.query(ModelVersion).count(),
        }
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    try:
        summary = seed_database()
    except Exception as exc:  # noqa: BLE001 - tampilkan pesan ramah di CLI
        print("SEEDING GAGAL:", exc)
        raise SystemExit(1)

    print("================================")
    print("ATSA DATABASE SEEDING BERHASIL")
    print("================================")
    print("Kategori sampah :", summary["categories"])
    print("Level pengguna  :", summary["levels"])
    print("Tips harian     :", summary["daily_tips"])
    print("Versi model     :", summary["model_versions"])
    print("================================")
