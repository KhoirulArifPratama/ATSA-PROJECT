import os
from pathlib import Path

from dotenv import load_dotenv

# Mengambil lokasi file .env (backend/.env)
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"

# Membaca konfigurasi environment
load_dotenv(ENV_PATH)


def _read_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _read_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


# ------------------------------------------------------------
# Identitas aplikasi
# ------------------------------------------------------------
APP_NAME = "ATSA Backend API"
APP_VERSION = "1.0.0"
ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()

# ------------------------------------------------------------
# Database PostgreSQL
# ------------------------------------------------------------
# DATABASE_URL diprioritaskan bila ada (umum dipakai layanan hosting
# seperti Render/Railway/Heroku). Format:
#   postgresql://user:password@host:5432/nama_database
DATABASE_URL = (os.getenv("DATABASE_URL") or "").strip()
DB_SSLMODE = (os.getenv("DB_SSLMODE") or "").strip()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "atsa_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# ------------------------------------------------------------
# Perilaku API
# ------------------------------------------------------------
# Di bawah nilai ini scan ditandai "low_confidence".
# 0,55 dipilih dari studi ambang pada 1.723 gambar uji: menerima ±88% foto
# dengan akurasi ±95%; ambang 0,70 menolak ±21% foto yang sebenarnya benar.
MIN_CONFIDENCE = _read_float("MIN_CONFIDENCE", 0.55)

# Batas unggah foto (frontend membatasi 15 MB).
MAX_UPLOAD_BYTES = _read_int("MAX_UPLOAD_BYTES", 15 * 1024 * 1024)

# Origin frontend yang diizinkan. Default hanya alamat pengembangan Vite.
# Di produksi, isi dengan domain frontend, misal:
#   CORS_ORIGINS=https://atsa.vercel.app
_DEFAULT_CORS = (
    "http://localhost:5173,http://127.0.0.1:5173,"
    "http://localhost:4173,http://127.0.0.1:4173"
)
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", _DEFAULT_CORS).split(",")
    if origin.strip()
] or ["http://localhost:5173"]

# Seed kategori/level/tips otomatis saat aplikasi start (opsional).
AUTO_SEED = _read_bool("AUTO_SEED", False)

# ------------------------------------------------------------
# Rate limit (in-memory, cukup untuk satu instance)
# ------------------------------------------------------------
RATE_LIMIT_ENABLED = _read_bool("RATE_LIMIT_ENABLED", True)
RATE_LIMIT_REQUESTS = max(1, _read_int("RATE_LIMIT_REQUESTS", 60))
RATE_LIMIT_WINDOW_SECONDS = max(1, _read_int("RATE_LIMIT_WINDOW_SECONDS", 60))
