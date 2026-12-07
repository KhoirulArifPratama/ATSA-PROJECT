"""Endpoint GET/DELETE /api/history — riwayat scan per perangkat."""

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from app.api.deps import require_device_id
from app.core.database import get_db
from app.services.scans import delete_device_data, list_history

router = APIRouter(prefix="/api", tags=["history"])


@router.get("/history", summary="Riwayat scan perangkat")
def history(
    limit: int = Query(default=20, ge=1, le=100),
    device_id: str | None = Query(default=None, description="ID perangkat (opsional)"),
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    db: Session = Depends(get_db),
):
    resolved = require_device_id(x_device_id, device_id)
    return list_history(db, resolved, limit=limit)


@router.delete("/history", summary="Hapus seluruh data scan perangkat")
def clear_history(
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    db: Session = Depends(get_db),
):
    resolved = require_device_id(x_device_id)
    deleted = delete_device_data(db, resolved)
    return {"ok": True, "deleted_scans": deleted}
