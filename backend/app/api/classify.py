"""Endpoint POST /api/classify — inti aplikasi ATSA."""

import logging
from time import perf_counter

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import resolve_device_id
from app.core.config import MIN_CONFIDENCE
from app.core.database import get_db
from app.labels import category_payload, get_category
from app.services.classifier import MODEL_NAME, predict
from app.services.images import read_upload, validate_image
from app.services.scans import record_scan

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["classify"])


@router.post("/classify", summary="Klasifikasi foto sampah")
async def classify(
    request: Request,
    image: UploadFile = File(..., description="Foto JPG/PNG/WebP (field: image)"),
    device_id: str | None = Form(default=None, description="ID perangkat (opsional)"),
    db: Session = Depends(get_db),
):
    started = perf_counter()

    # 1. Baca + validasi berkas (maks. 15 MB, JPG/PNG/WebP).
    data = await read_upload(image)
    validate_image(data, image.content_type)

    # 2. Inferensi. Ganti isi app/services/classifier.py dengan model asli.
    prediction = predict(data, image.filename)
    latency_ms = int((perf_counter() - started) * 1000)

    # 3. Simpan scan hanya bila ada identitas perangkat dan objeknya sampah.
    #    Tanpa device id, klasifikasi tetap jalan tetapi tidak disimpan.
    #    Foto orang/hewan/benda ("bukan sampah") tidak masuk riwayat/poin.
    resolved_device = resolve_device_id(request.headers.get("x-device-id"), device_id)
    persisted = False
    scan_id = None
    warning = None

    if not prediction.is_waste:
        warning = (
            "Objek terdeteksi sebagai bukan sampah; hasil tidak disimpan."
        )
    elif resolved_device is None:
        warning = "Header X-Device-Id tidak dikirim; hasil tidak disimpan."
    else:
        try:
            scan_id, _ = record_scan(db, resolved_device, prediction, latency_ms)
            persisted = True
        except SQLAlchemyError:
            db.rollback()
            warning = "Hasil klasifikasi berhasil, tetapi gagal disimpan ke database."
            logger.exception("Gagal menyimpan scan ke database")

    meta = get_category(prediction.label)

    if prediction.is_waste:
        status = (
            "success" if prediction.confidence >= MIN_CONFIDENCE else "low_confidence"
        )
        tips = meta.how_to_sort if meta else ""
    else:
        status = "not_waste"
        tips = (
            "Objek ini sepertinya bukan sampah. Arahkan kamera ke sampah "
            "yang ingin dipilah, ya."
        )

    return {
        "label": prediction.label,
        "confidence": prediction.confidence,
        "is_waste": prediction.is_waste,
        "tips": tips,
        "scan_id": str(scan_id) if scan_id else None,
        "status": status,
        "model": MODEL_NAME,
        "latency_ms": latency_ms,
        "persisted": persisted,
        "warning": warning,
        "category": category_payload(prediction.label),
        "top_predictions": [
            {"label": label, "confidence": score}
            for label, score in prediction.scores
        ],
    }
