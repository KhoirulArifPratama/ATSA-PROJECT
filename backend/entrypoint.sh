#!/bin/sh
set -e

# Jalankan migrasi & seed saat container start (bisa dimatikan lewat env).
if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "[ATSA] Menjalankan migrasi database..."
  alembic upgrade head
fi

if [ "${RUN_SEED:-true}" = "true" ]; then
  echo "[ATSA] Menjalankan seed data awal..."
  python -m app.seed
fi

echo "[ATSA] Menjalankan server di port ${PORT:-8000}..."
exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-8000}" \
  --proxy-headers \
  --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-*}"
