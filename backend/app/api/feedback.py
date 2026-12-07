"""Endpoint POST /api/feedback — koreksi hasil klasifikasi."""

from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, model_validator
from sqlalchemy.orm import Session

from app.api.deps import require_device_id
from app.core.database import get_db
from app.labels import normalize_label
from app.services.scans import record_feedback

router = APIRouter(prefix="/api", tags=["feedback"])


class FeedbackIn(BaseModel):
    scan_id: UUID
    correct_label: str | None = None
    is_correct: bool | None = None
    note: str | None = None

    @model_validator(mode="after")
    def validate_payload(self):
        if self.correct_label is None and self.is_correct is None:
            raise ValueError("Isi correct_label atau is_correct.")
        if self.correct_label is not None:
            label = normalize_label(self.correct_label)
            if label is None:
                raise ValueError(
                    "correct_label harus salah satu: "
                    "organik, plastik, kertas, kaca, logam, b3."
                )
            self.correct_label = label
        return self


@router.post("/feedback", summary="Kirim koreksi hasil AI")
def feedback(
    payload: FeedbackIn,
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    db: Session = Depends(get_db),
):
    device_id = require_device_id(x_device_id)

    result = record_feedback(
        db,
        device_id=device_id,
        scan_id=payload.scan_id,
        correct_label=payload.correct_label,
        is_correct=payload.is_correct,
        note=payload.note,
    )
    if result is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "SCAN_NOT_FOUND",
                "message": "scan_id tidak ditemukan untuk perangkat ini.",
            },
        )

    return {
        "ok": True,
        "scan_id": str(result.scan_id),
        "is_correct": result.is_correct,
        "corrected_label": payload.correct_label,
    }
