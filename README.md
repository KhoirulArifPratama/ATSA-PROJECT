# ATSA — AI Trash Sorting Assistant

Aplikasi pemilahan sampah berbasis foto. Frontend **Vite + Vanilla JS**,
backend **FastAPI + PostgreSQL**, dengan alur pindai, panduan, riwayat,
gamifikasi, dan mode demo.

> **Tanpa login.** Identitas disimpan per perangkat (`X-Device-Id` di
> localStorage), jadi riwayat & poin tidak ikut pindah browser/HP.

## Fitur

- 10 layar: Beranda, Pilih Sumber, Kamera, Pratinjau, Memuat, Hasil,
  AI Kurang Yakin, Panduan, Riwayat, Profil.
- Klasifikasi foto lewat backend (`POST /api/classify`) dengan model
  MobileNetV3 (ONNX Runtime, akurasi test 90,71% untuk 7 kelas).
- Deteksi "bukan sampah": foto orang, hewan, atau benda lain dikenali
  dan tidak dihitung sebagai pindaian/riwayat.
- Riwayat, poin, level, dan streak.
- Panduan 6 kategori: organik, plastik, kertas, kaca, logam, B3.
- Mode demo (`?demo=low`, `?demo=error`, `?demo=plastik`, `?demo=bukan`)
  untuk presentasi.
- Tema gelap, getaran, PWA, responsive.
- Backend: migrasi Alembic, seed, validasi gambar, rate limit, CORS.

## Struktur

```
.
├── src/                 # Frontend (Vite)
│   ├── config/          # API & environment
│   ├── core/            # Router, storage, device id
│   ├── pages/           # 10 layar
│   ├── services/        # API client, klasifikasi, riwayat
│   └── ui/ styles/ data/
├── backend/             # FastAPI
│   ├── app/api/         # Endpoint
│   ├── app/services/    # Classifier, validasi gambar, scan
│   ├── app/models/      # 9 tabel SQLAlchemy
│   ├── alembic/         # Migrasi
│   ├── model/           # Model ONNX + metadata
│   ├── training/        # Skrip latih & ekspor model
│   └── README.md
├── docs/API-CONTRACT.md # Kontrak API
├── DEPLOYMENT.md        # Panduan deploy
├── docker-compose.yml   # Backend + PostgreSQL
└── render.yaml          # Blueprint Render
```

## Menjalankan lokal

### 1. Backend

Butuh Python 3.10+ dan PostgreSQL.

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env          # isi DB_PASSWORD

createdb -U postgres atsa_db
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

Cek: <http://localhost:8000/api/health> → `"database": "connected"`.

### 2. Frontend

```powershell
copy .env.example .env
# isi:
# VITE_API_BASE_URL=http://localhost:8000
# VITE_USE_MOCK=false

npm install
npm run dev
```

Buka <http://localhost:5173>. Backend dianggap terhubung bila
`VITE_API_BASE_URL` terisi dan `VITE_USE_MOCK=false`. Status koneksi
layanan tampil di halaman **Pengaturan**.

### 3. Docker (opsional)

```bash
POSTGRES_PASSWORD=password-kuat docker compose up -d --build
```

API di `http://localhost:8000`; migrasi + seed otomatis.

## Konfigurasi

Frontend (`.env`):

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_USE_MOCK=false
VITE_MIN_CONFIDENCE=0.55
VITE_API_TIMEOUT_MS=15000
```

Backend (`backend/.env`): lihat [`backend/.env.example`](backend/.env.example).
Variabel penting: `DATABASE_URL` atau `DB_*`, `CORS_ORIGINS`, dan
`RATE_LIMIT_*`.

## Endpoint

| Metode | Endpoint | Keterangan |
|--------|----------|------------|
| POST | `/api/classify` | Klasifikasi foto (multipart `image`) |
| POST | `/api/feedback` | Koreksi hasil AI |
| GET | `/api/history` | Riwayat per perangkat |
| DELETE | `/api/history` | Hapus data perangkat |
| GET | `/api/health` | Cek koneksi |
| GET | `/api/v1/db-health` | Cek database |

Detail lengkap: [`docs/API-CONTRACT.md`](docs/API-CONTRACT.md).

## Scripts

| Perintah | Fungsi |
|----------|--------|
| `npm run dev` | Server pengembangan Vite |
| `npm run build` | Build produksi ke `dist/` |
| `npm run preview` | Jalankan hasil build |
| `alembic upgrade head` | Migrasi database |
| `python -m app.seed` | Seed data awal |
| `uvicorn app.main:app --reload` | Jalankan backend |

## Deploy

Ikuti [`DEPLOYMENT.md`](DEPLOYMENT.md). Ringkasnya:

- Backend + PostgreSQL: Render (blueprint `render.yaml`) atau Docker.
- Frontend: Netlify / Vercel (`netlify.toml` / `vercel.json`).
- Isi `CORS_ORIGINS` dengan domain frontend dan `VITE_API_BASE_URL`
  dengan URL backend.

## Catatan

- **Model AI asli**: MobileNetV3-Small (ONNX Runtime, input 160×160) yang
  dilatih pada 17.284 gambar sampah publik + contoh non-sampah, termasuk
  3.939 foto sampah asli di lingkungan TPA (*RealWaste*). Akurasi test
  **90,71%** dengan TTA (1.723 gambar, 7 kelas termasuk `bukan_sampah`);
  foto sampah dunia nyata naik dari 50,00% ke 89,34%.
  Detail di [`backend/model/README.md`](backend/model/README.md).
- Jika berkas model tidak ada, backend otomatis memakai classifier demo
  (nama berkas + hash gambar) supaya aplikasi tetap jalan. Cek
  `model_ready` di `/api/health`.
- Tanpa login, `X-Device-Id` hanya pemisah data, **bukan pengaman**.
- Rate limit disimpan di memori proses (cukup untuk satu instance).
- Foto tidak disimpan di server; hanya hasil klasifikasi.
- Detail keamanan & batasan: [`DEPLOYMENT.md`](DEPLOYMENT.md).
