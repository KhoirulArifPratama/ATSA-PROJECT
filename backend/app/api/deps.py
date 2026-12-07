"""Helper identitas perangkat untuk endpoint API."""

from fastapi import HTTPException

from app.services.scans import normalize_device_id


def resolve_device_id(
    header_value: str | None,
    explicit: str | None = None,
) -> str | None:
    """Prioritas: nilai eksplisit (form/query) -> header X-Device-Id."""
    return normalize_device_id(explicit or header_value)


def require_device_id(
    header_value: str | None,
    explicit: str | None = None,
) -> str:
    """Wajibkan identitas perangkat untuk data yang bersifat privat."""
    device_id = resolve_device_id(header_value, explicit)
    if device_id is None:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "DEVICE_ID_REQUIRED",
                "message": "Header X-Device-Id wajib dikirim.",
            },
        )
    return device_id
