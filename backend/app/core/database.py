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


def _build_database_url() -> URL:
    """Pakai DATABASE_URL bila tersedia; jika tidak, susun dari DB_*."""
    if DATABASE_URL:
        raw = DATABASE_URL

        # Samakan skema URL umum hosting dengan driver psycopg2.
        if raw.startswith("postgres://"):
            raw = "postgresql+psycopg2://" + raw[len("postgres://") :]
        elif raw.startswith("postgresql://"):
            raw = "postgresql+psycopg2://" + raw[len("postgresql://") :]

        return make_url(raw)

    return URL.create(
        drivername="postgresql+psycopg2",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=int(DB_PORT),
        database=DB_NAME,
    )


DATABASE_URL_OBJ = _build_database_url()
DATABASE_URL_STRING = DATABASE_URL_OBJ.render_as_string(hide_password=False)

# sslmode hanya ditambahkan bila diminta dan belum ada di URL.
_connect_args = {}
if DB_SSLMODE and "sslmode=" not in DATABASE_URL_STRING:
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
