# ATSA Backend

API **FastAPI + SQLAlchemy + PostgreSQL** untuk ATSA — AI Trash Sorting
Assistant. Sudah disesuaikan dengan frontend di root repo.

## Fitur

- `POST /api/classify` — klasifikasi foto (JPG/PNG/WebP, maks 15 MB)
  memakai MobileNetV3 ONNX (atau fallback demo bila model tidak ada).
- `POST /api/feedback` — koreksi hasil AI.
- `GET /api/history` — riwayat scan per perangkat.
- `DELETE /api/history` — hapus seluruh data scan perangkat.
- `GET /api/health` — cek koneksi backend.
- `GET /api/v1/db-health` — cek koneksi PostgreSQL.
- Migrasi Alembic + seed kategori/level/tips/versi model.
- CORS, rate limit, validasi gambar, dan penanganan error database.
- Dukungan `DATABASE_URL` untuk hosting (Render/Railway/Heroku).

## Tanpa login

Identitas pengguna adalah header `X-Device-Id` (8–64 karakter) yang dibuat
otomatis oleh frontend dan disimpan di localStorage. Tanpa header ini:

- `/api/classify` tetap memproses foto tetapi tidak menyimpan scan.
- `/api/feedback`, `/api/history`, dan `DELETE /api/history` membalas `400`.

`X-Device-Id` **bukan autentikasi** — hanya pemisah data antar perangkat.

## Struktur

```
backend/
├── app/
│   ├── api/            # health, classify, feedback, history
│   ├── core/           # config, database, middleware (rate limit)
│   ├── models/         # 9 tabel SQLAlchemy
│   ├── services/       # classifier, validasi gambar, scan/statistik
│   ├── labels.py       # pemetaan label AI <-> kode DB <-> id frontend
│   ├── main.py         # entry point FastAPI
│   └── seed.py         # seed data awal
├── alembic/            # migrasi database
├── Dockerfile
├── entrypoint.sh       # migrasi + seed + uvicorn
├── requirements.txt
└── .env.example
```

## Menjalankan lokal

Butuh **Python 3.10+** dan **PostgreSQL**.

```bash
cd backend

python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
# source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
# sesuaikan DB_USER / DB_PASSWORD

createdb -U postgres atsa_db
# atau: psql -U postgres -c "CREATE DATABASE atsa_db;"

alembic upgrade head
python -m app.seed

uvicorn app.main:app --reload --port 8000
```

- API: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>
- Health: <http://localhost:8000/api/health>

## Docker

Dari root repo:

```bash
POSTGRES_PASSWORD=password-kuat docker compose up -d --build
```

Atau build backend saja:

```bash
cd backend
docker build -t atsa-backend .
docker run --env-file .env -p 8000:8000 atsa-backend
```

`entrypoint.sh` menjalankan migrasi + seed sebelum server start.
Matikan dengan `RUN_MIGRATIONS=false` / `RUN_SEED=false`.

## Deploy

Lihat [`../DEPLOYMENT.md`](../DEPLOYMENT.md). Untuk Render, repo sudah punya
`render.yaml` di root. Pastikan env berikut diisi:

| Variable | Contoh |
|----------|--------|
| `DATABASE_URL` | otomatis dari Render |
| `CORS_ORIGINS` | `https://atsa-kamu.netlify.app` |
| `ENVIRONMENT` | `production` |

## Konfigurasi penting

| Variable | Default | Keterangan |
|----------|---------|------------|
| `DATABASE_URL` | — | Prioritas utama |
| `DB_HOST` / `DB_PORT` | localhost / 5432 | Jika tanpa `DATABASE_URL` |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` | atsa_db / postgres / — | Kredensial |
| `DB_SSLMODE` | — | `require` untuk DB ber-SSL |
| `CORS_ORIGINS` | localhost:5173, dll | Batasi saat produksi |
| `MIN_CONFIDENCE` | 0.55 | Batas `low_confidence` |
| `MAX_UPLOAD_BYTES` | 15728640 | 15 MB |
| `RATE_LIMIT_ENABLED` | true | Aktif/nonaktif |
| `RATE_LIMIT_REQUESTS` | 60 | Per jendela |
| `RATE_LIMIT_WINDOW_SECONDS` | 60 | Detik |
| `AUTO_SEED` | false | Seed saat start |
| `MODEL_DIR` | `model` | Folder model |
| `MODEL_PATH` | `model/waste_classifier.onnx` | Berkas model ONNX |
| `MODEL_METADATA_PATH` | `model/waste_classifier.json` | Metadata kelas & preprocessing |
| `MODEL_TTA` | true | Rata-rata 5 crop saat inferensi (akurasi lebih stabil) |

## Model AI

`app/services/classifier.py` memuat model ONNX sekali (lazy) lalu memakai
preprocessing dari `model/waste_classifier.json`:

- Arsitektur: MobileNetV3-Small, transfer learning ImageNet.
- Input: 160×160, resize sisi terpendek 182, normalisasi ImageNet.
- Kelas: `b3, bukan_sampah, kaca, kertas, logam, organik, plastik`.
- Akurasi test: **90,71%** dengan TTA (1.723 gambar); recall `bukan_sampah`
  96,32%. Foto sampah dunia nyata (TPA) naik dari 50,00% ke 89,34%.
- Latensi inference CPU: ±3–5 ms per crop, ±26 ms per gambar dengan TTA.

Berkas model (±6 MB) ikut di-commit agar deploy tidak melatih ulang.
Detail dataset, metrik per kelas, dan cara melatih ulang ada di
[`model/README.md`](model/README.md) dan
[`training/README.md`](training/README.md).

Jika model atau ONNX Runtime tidak tersedia, `predict()` otomatis jatuh ke
classifier demo (nama berkas + hash gambar). Aplikasi tetap jalan, tetapi
akurasinya bukan akurasi model. Status bisa dicek lewat
`GET /api/health` → `model_ready`.

Kontrak `Prediction` dan respons API tidak berubah saat model diganti.

## Catatan keamanan

- Rate limit in-memory: berlaku per proses. Untuk banyak instance, gunakan
  rate limit di reverse proxy atau Redis.
- Batasi `CORS_ORIGINS` ke domain frontend saat produksi.
- Jangan commit `backend/.env`.
- HTTPS wajib saat produksi.
- Foto tidak disimpan; hanya metadata hasil klasifikasi.
