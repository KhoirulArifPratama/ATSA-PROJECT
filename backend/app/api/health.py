"""Endpoint kesehatan API dan database."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import APP_NAME, APP_VERSION, DB_NAME, ENVIRONMENT
from app.core.database import get_db
from app.services import classifier
from app.services.images import ALLOWED_FORMATS

router = APIRouter(tags=["health"])


def _check_database(db: Session) -> bool:
    try:
        db.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False


@router.get("/api/health", summary="Cek koneksi backend")
@router.get("/api/v1/health", summary="Cek koneksi backend (versi v1)")
def health(db: Session = Depends(get_db)):
    database_ok = _check_database(db)
    return {
        "status": "ok",
        "service": APP_NAME,
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "model": classifier.MODEL_NAME,
        "model_version": classifier.MODEL_VERSION,
        "model_framework": classifier.MODEL_FRAMEWORK,
        "model_ready": classifier.model_available(),
        "database": "connected" if database_ok else "unavailable",
        "database_name": DB_NAME,
        "formats": sorted(ALLOWED_FORMATS),
        "message": "ATSA Backend is running",
    }


@router.get("/api/v1/db-health", summary="Cek koneksi PostgreSQL")
def database_health(db: Session = Depends(get_db)):
    if not _check_database(db):
        raise HTTPException(
            status_code=503,
            detail={
                "code": "DATABASE_UNAVAILABLE",
                "message": "Database connection failed",
            },
        )

    return {
        "status": "connected",
        "database": DB_NAME,
        "message": "PostgreSQL connection successful",
    }
