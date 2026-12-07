import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.classify import router as classify_router
from app.api.feedback import router as feedback_router
from app.api.health import router as health_router
from app.api.history import router as history_router
from app.core.config import (
    APP_NAME,
    APP_VERSION,
    AUTO_SEED,
    CORS_ORIGINS,
    MAX_UPLOAD_BYTES,
    RATE_LIMIT_ENABLED,
    RATE_LIMIT_REQUESTS,
    RATE_LIMIT_WINDOW_SECONDS,
)
from app.core.middleware import BodySizeLimitMiddleware, RateLimitMiddleware

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if AUTO_SEED:
        try:
            from app.seed import seed_database

            counts = seed_database()
            logger.info("Seed database selesai: %s", counts)
        except Exception:  # noqa: BLE001 - jangan gagalkan start karena seed
            logger.exception("Seed database otomatis gagal")
    yield


app = FastAPI(
    title=APP_NAME,
    description="AI Trash Sorting Assistant API",
    version=APP_VERSION,
    lifespan=lifespan,
)

# Urutan pemasangan penting: CORS dipasang terakhir agar menjadi middleware
# terluar dan header CORS tetap ada pada respons 413/429.
app.add_middleware(BodySizeLimitMiddleware, max_bytes=MAX_UPLOAD_BYTES)
if RATE_LIMIT_ENABLED:
    app.add_middleware(
        RateLimitMiddleware,
        requests=RATE_LIMIT_REQUESTS,
        window_seconds=RATE_LIMIT_WINDOW_SECONDS,
    )

# Frontend berjalan di origin berbeda, jadi CORS wajib.
# Batasi CORS_ORIGINS ke domain frontend saat produksi.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

app.include_router(health_router)
app.include_router(classify_router)
app.include_router(feedback_router)
app.include_router(history_router)


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(_: Request, exc: SQLAlchemyError):
    logger.exception("Kesalahan database", exc_info=exc)
    return JSONResponse(
        status_code=503,
        content={
            "detail": {
                "code": "DATABASE_UNAVAILABLE",
                "message": "Database tidak tersedia. Coba lagi sebentar.",
            }
        },
    )


@app.get("/", tags=["root"])
def root():
    return {
        "message": "Welcome to ATSA Backend API",
        "status": "running",
        "version": APP_VERSION,
        "docs": "/docs",
    }
