"""Entry point serverless Vercel untuk backend ATSA.

Vercel mendeteksi variabel `app` sebagai aplikasi ASGI (FastAPI).
Modul backend memakai import absolut `app.*`, jadi folder `backend`
harus ada di sys.path.
"""

from __future__ import annotations

import os
import sys

BACKEND_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"
)

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.main import app  # noqa: E402  (import setelah sys.path diatur)

__all__ = ["app"]
