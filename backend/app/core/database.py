import ssl

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import (
    DATABASE_URL,
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_SSLMODE,
    DB_USER,
)


def _pick_driver() -> str:
    """Pilih driver PostgreSQL yang tersedia.

    Lingkungan serverless (mis. Vercel) tidak memasang psycopg2 karena wheel-nya
    membawa libssl/libpq sendiri (±12 MB). pg8000 murni Python (±0,4 MB) dan
    memakai modul ssl bawaan, jadi dipakai sebagai gantinya.
    """
    try:
        import psycopg2  # noqa: F401

        return "psycopg2"
    except Exception:
        return "pg8000"


def _pg8000_ssl_context() -> ssl.SSLContext:
    """Konteks TLS untuk pg8000; memakai CA bundle certifi bila tersedia."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


DRIVER = _pick_driver()
_LOCAL_HOSTS = {"", "localhost", "127.0.0.1", "::1"}


def _build_database_url() -> URL:
    """Pakai DATABASE_URL bila tersedia; jika tidak, susun dari DB_*."""
    if DATABASE_URL:
        raw = DATABASE_URL

        # Samakan skema URL umum hosting (postgres://) dengan driver aktif.
        if raw.startswith("postgres://"):
            raw = "postgresql://" + raw[len("postgres://") :]

        url = make_url(raw).set(drivername=f"postgresql+{DRIVER}")

        # pg8000 tidak mengenal parameter sslmode (SSL diatur lewat SSLContext).
        if DRIVER == "pg8000":
            url = url.set(
                query={k: v for k, v in url.query.items() if k != "sslmode"}
            )

        return url

    return URL.create(
        drivername=f"postgresql+{DRIVER}",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=int(DB_PORT),
        database=DB_NAME,
    )


DATABASE_URL_OBJ = _build_database_url()
DATABASE_URL_STRING = DATABASE_URL_OBJ.render_as_string(hide_password=False)

# Argumen koneksi tambahan sesuai driver yang dipakai.
_connect_args = {}
if DRIVER == "pg8000":
    # pg8000 tidak membaca sslmode; aktifkan TLS untuk host non-lokal.
    if (DATABASE_URL_OBJ.host or "").lower() not in _LOCAL_HOSTS:
        _connect_args["ssl_context"] = _pg8000_ssl_context()
elif DB_SSLMODE and "sslmode=" not in DATABASE_URL_STRING:
    # sslmode hanya ditambahkan bila diminta dan belum ada di URL.
    _connect_args["sslmode"] = DB_SSLMODE

# Membuat engine database
engine = create_engine(
    DATABASE_URL_OBJ,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args=_connect_args,
)

# Membuat session database
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# Base untuk model database
Base = declarative_base()


# Dependency untuk mendapatkan koneksi database
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
