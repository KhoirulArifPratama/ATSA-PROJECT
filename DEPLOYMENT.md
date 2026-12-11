# Panduan Deploy ATSA

Ada tiga cara. Paling mudah: **Render (backend + database) + Netlify/Vercel (frontend)**.

> Catatan: aplikasi ini **tanpa login**. Data dipisahkan per perangkat lewat
> `X-Device-Id` yang dibuat otomatis di browser.

---

## Status deploy saat ini — Vercel + Neon (gratis, tanpa kartu)

ATSA sudah berjalan di:

| Bagian | Alamat |
|---|---|
| Frontend (SPA) | <https://atsa-lake.vercel.app> |
| Backend (FastAPI serverless) | <https://atsa-lake.vercel.app/api> |
| Health check | <https://atsa-lake.vercel.app/api/health> |
| Database | Neon Postgres `atsa-db` (Singapore) |

Arsitektur: Vite build → CDN Vercel, FastAPI dibungkus `api/index.py` sebagai
fungsi serverless (region `sin1`, memori 1 GB), model `waste_classifier.onnx`
ikut di bundel, driver database `pg8000` (bukan `psycopg2`) supaya bundel
fungsi tetap di bawah batas 225 MB Vercel.

Keterbatasan yang perlu diketahui:

- Upload dibatasi **4,5 MB** (batas Vercel). Frontend otomatis mengecilkan foto
  di browser sebelum dikirim (`shrinkForUpload` di `src/services/api.client.js`).
- **Cold start** 0,8–2 detik setelah idle; request berikutnya ±0,4–1 detik.
- Migrasi/seed **tidak** dijalankan otomatis di Vercel (tidak ada `entrypoint.sh`).
  Jalankan sekali dari lokal: `alembic upgrade head` lalu `python -m app.seed`
  dengan `DATABASE_URL` produksi.

Redeploy: `vercel deploy --prod --yes` (atau push ke `main` bila sudah terhubung
ke GitHub). Env yang dipakai: `DATABASE_URL`, `ENVIRONMENT`,
`MAX_UPLOAD_BYTES`, `RATE_LIMIT_ENABLED`, `CORS_ORIGINS`,
`VITE_API_BASE_URL`, `VITE_USE_MOCK`.

---

## Opsi A — Render + Netlify (rekomendasi)

### 1. Push repo ke GitHub

Pastikan `.env` dan `backend/.env` **tidak** ikut ter-commit (sudah di-`.gitignore`).

```bash
git add .
git commit -m "ATSA: frontend + backend siap deploy"
git push origin main
```

### 2. Deploy backend di Render

1. Buka <https://render.com> → **New** → **Blueprint**.
2. Pilih repo GitHub kamu. Render membaca `render.yaml` di root.
3. Klik **Apply**. Render akan membuat:
   - PostgreSQL `atsa-db`
   - Web service `atsa-backend` (folder `backend/`)
4. Saat diminta, isi env `CORS_ORIGINS` sementara dengan `http://localhost:5173`
   (nanti diganti domain frontend).
5. Tunggu deploy selesai, lalu tes:
   - `https://<nama-service>.onrender.com/api/health`
   - harus muncul `"database": "connected"`.

Migrasi + seed otomatis dijalankan oleh `backend/entrypoint.sh`.

### 3. Deploy frontend di Netlify

1. Buka <https://app.netlify.com> → **Add new site** → **Import an existing project**.
2. Pilih repo yang sama. Netlify membaca `netlify.toml`.
3. Tambahkan environment variables:
   ```
   VITE_API_BASE_URL = https://<nama-service>.onrender.com
   VITE_USE_MOCK     = false
   VITE_API_TIMEOUT_MS = 45000
   ```
4. Deploy. Setelah dapat domain (mis. `https://atsa-kamu.netlify.app`),
   kembali ke Render → service backend → **Environment** → ubah:
   ```
   CORS_ORIGINS = https://atsa-kamu.netlify.app
   ```
5. Redeploy backend (Render biasanya otomatis saat env berubah).

### 4. Tes

1. Buka situs Netlify.
2. Profil → **Uji koneksi** → harus muncul "Backend merespons dalam … ms".
3. Scan foto → hasil masuk dan tersimpan.
4. Riwayat/poin tetap tersimpan di browser perangkat tersebut.

### Alternatif frontend: Vercel

1. Import repo di <https://vercel.com>.
2. Framework: **Vite**. Build: `npm run build`. Output: `dist`.
3. Tambahkan env yang sama seperti Netlify.
4. Tambahkan domain Vercel ke `CORS_ORIGINS` di Render.

---

## Opsi B — Docker Compose di VPS

Cocok kalau punya server sendiri (VPS).

```bash
git clone <repo> atsa
cd atsa

# Ganti password database
export POSTGRES_PASSWORD='password-kuat'
export CORS_ORIGINS='https://domain-frontend-kamu'

docker compose up -d --build
docker compose logs -f api
```

- API: `http://IP-SERVER:8000`
- Migrasi + seed berjalan otomatis saat container start.
- Data PostgreSQL disimpan di volume `atsa_pgdata`.

Untuk HTTPS, taruh reverse proxy di depan port 8000 (Caddy/Nginx) atau
gunakan Cloudflare Tunnel. Contoh Caddy:

```
atsa.domainkamu.com {
    reverse_proxy 127.0.0.1:8000
}
```

Frontend bisa di-build lokal lalu di-host statis:

```bash
cp .env.production.example .env.production
# edit VITE_API_BASE_URL
npm ci
npm run build
# unggah folder dist/ ke hosting statis
```

---

## Opsi C — Jalankan manual (tanpa Docker)

Backend:

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # Linux/macOS
pip install -r requirements.txt
cp .env.example .env             # isi DB_PASSWORD
alembic upgrade head
python -m app.seed
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:

```bash
npm ci
npm run build
npm run preview                  # tes hasil build
```

---

## Referensi environment

### Backend (`backend/.env`)

| Variable | Wajib | Default | Keterangan |
|----------|:-----:|---------|------------|
| `DATABASE_URL` | tidak | — | Prioritas utama; format `postgresql://...` |
| `DB_HOST` / `DB_PORT` | tidak | localhost / 5432 | Dipakai bila `DATABASE_URL` kosong |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` | ya* | atsa_db / postgres / — | Kredensial database |
| `DB_SSLMODE` | tidak | — | Misal `require` untuk DB yang mewajibkan SSL |
| `ENVIRONMENT` | tidak | development | `production` saat deploy |
| `CORS_ORIGINS` | ya saat deploy | localhost:5173 | Domain frontend, pisah koma |
| `MIN_CONFIDENCE` | tidak | 0.55 | Batas `low_confidence` |
| `MAX_UPLOAD_BYTES` | tidak | 15728640 | 15 MB |
| `RATE_LIMIT_ENABLED` | tidak | true | Aktif/nonaktif |
| `RATE_LIMIT_REQUESTS` | tidak | 60 | Jumlah request |
| `RATE_LIMIT_WINDOW_SECONDS` | tidak | 60 | Jendela waktu |
| `AUTO_SEED` | tidak | false | Seed saat start (Docker sudah via entrypoint) |
| `RUN_MIGRATIONS` / `RUN_SEED` | tidak | true | Khusus entrypoint Docker |
| `MODEL_DIR` / `MODEL_PATH` | tidak | `model` / `model/waste_classifier.onnx` | Lokasi model ONNX |
| `MODEL_METADATA_PATH` | tidak | `model/waste_classifier.json` | Metadata kelas & preprocessing |
| `MODEL_TTA` | tidak | true | Rata-rata 5 crop saat inferensi (bisa `0` untuk latensi minimum) |

\* Tidak wajib jika `DATABASE_URL` diisi.

### Frontend (`.env` / env hosting)

| Variable | Contoh | Keterangan |
|----------|--------|------------|
| `VITE_API_BASE_URL` | `https://api.atsa.id` | URL backend, tanpa `/` di akhir |
| `VITE_USE_MOCK` | `false` | `false` = pakai backend |
| `VITE_MIN_CONFIDENCE` | `0.55` | Batas layar "AI kurang yakin" |
| `VITE_API_TIMEOUT_MS` | `45000` | Naikkan untuk hosting cold start |

---

## Checklist sebelum publish

- [ ] `backend/.env` dan `.env` tidak ter-commit (`git status`).
- [ ] Password database bukan `postgres`/`123`.
- [ ] `CORS_ORIGINS` berisi domain frontend (bukan `*`).
- [ ] `VITE_USE_MOCK=false` dan `VITE_API_BASE_URL` benar.
- [ ] `/api/health` mengembalikan `"database": "connected"`.
- [ ] `/api/health` mengembalikan `"model_ready": true` dan
      `"model_framework": "onnxruntime"`.
- [ ] Scan foto berhasil dan `persisted: true`.
- [ ] Tombol "Hapus semua data" menghapus data server (cek `/api/history`).
- [ ] HTTPS aktif di frontend dan backend.

## Troubleshooting

| Gejala | Penyebab umum |
|--------|----------------|
| "Masih mode demo" | `VITE_USE_MOCK` masih true / URL kosong / dev server belum restart |
| CORS error | Domain frontend belum masuk `CORS_ORIGINS` |
| `503 DATABASE_UNAVAILABLE` | `DATABASE_URL`/kredensial salah, DB belum siap |
| Timeout saat scan | Cold start hosting; naikkan `VITE_API_TIMEOUT_MS` |
| `413 FILE_TOO_LARGE` | Foto > 15 MB |
| `429 RATE_LIMITED` | Terlalu banyak request; tunggu `Retry-After` |
| `model_ready: false` | `backend/model/waste_classifier.onnx` tidak ikut ter-deploy, atau `onnxruntime` gagal dimuat (cek log; di Docker butuh `libgomp1`) |
| Migrasi gagal saat deploy | Cek log Render/Docker; pastikan DB bisa diakses |
