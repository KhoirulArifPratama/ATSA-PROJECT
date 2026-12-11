# Kontrak API â€” ATSA

Dokumen ini menjelaskan API backend yang dipakai frontend ATSA.
Implementasinya ada di folder `backend/` (FastAPI + PostgreSQL).

- Base URL lokal: `http://localhost:8000`
- Dokumentasi interaktif: `/docs`
- Semua respons JSON memakai UTF-8.
- Tanpa login. Identitas pengguna adalah **perangkat**, lewat header
  `X-Device-Id` (string 8â€“64 karakter). Nilai ini **bukan autentikasi**,
  hanya pemisah data antar perangkat.

## Ringkasan endpoint

| Metode | Endpoint          | Wajib `X-Device-Id` | Keterangan |
|--------|-------------------|:-------------------:|------------|
| POST   | `/api/classify`   | tidak*              | Klasifikasi foto |
| POST   | `/api/feedback`   | ya                  | Koreksi hasil AI |
| GET    | `/api/history`    | ya                  | Riwayat scan perangkat |
| DELETE | `/api/history`    | ya                  | Hapus data scan perangkat |
| GET    | `/api/health`     | tidak               | Cek koneksi |
| GET    | `/api/v1/db-health` | tidak             | Cek koneksi database |

\* Tanpa `X-Device-Id`, klasifikasi tetap berjalan tetapi **tidak disimpan**
(`"persisted": false`, `"scan_id": null`).

---

## 1. `POST /api/classify`

**Request** â€” `multipart/form-data`

| Field | Tipe | Wajib | Keterangan |
|-------|------|:-----:|------------|
| `image` | file | ya | JPG/PNG/WebP, maks 15 MB |
| `device_id` | string | tidak | Alternatif header `X-Device-Id` |

**Response sukses â€” `200 OK`**

```json
{
  "label": "plastik",
  "confidence": 0.93,
  "is_waste": true,
  "tips": "Kosongkan isi kemasan, bilas jika diperlukan, ...",
  "scan_id": "0f1c2f7e-...",
  "status": "success",
  "model": "atsa-mobilenetv3-waste",
  "latency_ms": 57,
  "persisted": true,
  "warning": null,
  "category": {
    "label": "plastik",
    "code": "PLASTIC",
    "name": "Plastik",
    "bin_color": "Kuning",
    "bin_type": "Anorganik",
    "examples": "Botol plastik, kemasan makanan, gelas plastik",
    "how_to_sort": "Kosongkan isi kemasan, ...",
    "fun_fact": "Botol plastik tertentu dapat didaur ulang ...",
    "color_hex": "#EAB308"
  },
  "top_predictions": [
    { "label": "plastik", "confidence": 0.93 },
    { "label": "kertas", "confidence": 0.05 },
    { "label": "logam", "confidence": 0.02 }
  ]
}
```

- `label` salah satu dari: `organik`, `plastik`, `kertas`, `kaca`, `logam`,
  `b3`, atau `bukan_sampah` (validasi objek bukan sampah).
- `is_waste` = `false` bila model menilai foto bukan sampah (orang, hewan,
  benda utuh). Pada kasus ini `category` bernilai `null`, `status` =
  `not_waste`, dan hasil tidak disimpan ke riwayat/poin.
- `confidence` bernilai `0..1`.
- `status` = `success`, `low_confidence` (di bawah `MIN_CONFIDENCE`), atau
  `not_waste`.
- `persisted` = `false` bila perangkat tidak dikenal, objek bukan sampah,
  atau database gagal.

**Response "bukan sampah" â€” `200 OK`**

```json
{
  "label": "bukan_sampah",
  "confidence": 0.97,
  "is_waste": false,
  "tips": "Objek ini sepertinya bukan sampah. Arahkan kamera ke sampah ...",
  "scan_id": null,
  "status": "not_waste",
  "model": "atsa-mobilenetv3-waste",
  "latency_ms": 41,
  "persisted": false,
  "warning": "Objek terdeteksi sebagai bukan sampah; hasil tidak disimpan.",
  "category": null,
  "top_predictions": [
    { "label": "bukan_sampah", "confidence": 0.97 },
    { "label": "plastik", "confidence": 0.02 },
    { "label": "kertas", "confidence": 0.01 }
  ]
}
```

**Error**

| Status | `detail.code` | Arti |
|--------|---------------|------|
| 400 | `EMPTY_FILE` | Berkas kosong |
| 400 | `UNSUPPORTED_FILE` | Bukan gambar |
| 400 | `INVALID_IMAGE` | Gambar rusak |
| 400 | `UNSUPPORTED_FORMAT` | Bukan JPG/PNG/WebP |
| 400 | `IMAGE_TOO_SMALL` | Resolusi < 16 px |
| 413 | `FILE_TOO_LARGE` | Melebihi batas ukuran |
| 429 | `RATE_LIMITED` | Terlalu banyak request |
| 503 | `DATABASE_UNAVAILABLE` | Database mati (endpoint lain) |

**Contoh**

```bash
curl -X POST http://localhost:8000/api/classify \
  -H "X-Device-Id: 6f1c0f7a-..." \
  -F "image=@botol.jpg"
```

---

## 2. `POST /api/feedback`

Header `X-Device-Id` wajib. Scan harus milik perangkat tersebut.

```json
{
  "scan_id": "0f1c2f7e-...",
  "correct_label": "kertas",
  "note": "opsional"
}
```

`correct_label` opsional bila mengirim `is_correct`:

```json
{ "scan_id": "0f1c2f7e-...", "is_correct": true }
```

**Response**

```json
{
  "ok": true,
  "scan_id": "0f1c2f7e-...",
  "is_correct": false,
  "corrected_label": "kertas"
}
```

| Status | Arti |
|--------|------|
| 400 | `DEVICE_ID_REQUIRED` |
| 404 | `SCAN_NOT_FOUND` (tidak ada / bukan milik perangkat) |
| 422 | Label tidak dikenal / payload tidak valid |

---

## 3. `GET /api/history`

Header `X-Device-Id` wajib (atau query `?device_id=`).

Query opsional: `limit` (1â€“100, default 20).

**Response â€” array**

```json
[
  {
    "scan_id": "0f1c2f7e-...",
    "label": "plastik",
    "confidence": 0.93,
    "status": "success",
    "created_at": "2026-12-07T10:41:50+07:00"
  }
]
```

---

## 4. `DELETE /api/history`

Header `X-Device-Id` wajib. Menghapus seluruh scan + statistik perangkat.

**Response**

```json
{ "ok": true, "deleted_scans": 12 }
```

---

## 5. `GET /api/health`

Tidak butuh device id. Dipakai untuk memeriksa status layanan dan
kesiapan model (`model_ready`).

```json
{
  "status": "ok",
  "service": "ATSA Backend API",
  "version": "1.0.0",
  "environment": "production",
  "model": "atsa-mobilenetv3-waste",
  "model_version": "1.0.0",
  "model_framework": "onnxruntime",
  "model_ready": true,
  "database": "connected",
  "database_name": "atsa_db",
  "formats": ["JPEG", "PNG", "WEBP"],
  "message": "ATSA Backend is running"
}
```

`database` bisa bernilai `unavailable`; status HTTP tetap `200` supaya UI
bisa membedakan "server hidup tapi DB bermasalah".

---

## 6. Rate limit

Default: **60 request / 60 detik per IP** (bisa diubah lewat env).
Health check dan `/docs` tidak dihitung.

Header respons:

```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 59
```

Saat melewati batas: `429` + `Retry-After`.

> Rate limit disimpan di memori proses. Cukup untuk satu instance.
> Untuk banyak instance, pasang rate limit di reverse proxy/Redis.

---

## 7. Format label

| Label frontend | Kode DB | Nama |
|----------------|---------|------|
| `organik` | `ORGANIC` | Organik |
| `plastik` | `PLASTIC` | Plastik |
| `kertas` | `PAPER` | Kertas |
| `kaca` | `GLASS` | Kaca |
| `logam` | `METAL` | Logam |
| `b3` | `B3` | B3 / Berbahaya |

Alias Inggris juga diterima untuk feedback: `plastic`, `paper`, `cardboard`,
`glass`, `metal`, `aluminium`, `organic`, `hazardous`, `battery`, dll.

---

## 8. Konfigurasi frontend

Semua alamat berasal dari `.env` (lihat `.env.example`):

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_USE_MOCK=false
VITE_MIN_CONFIDENCE=0.55
VITE_API_TIMEOUT_MS=15000
VITE_API_CLASSIFY_PATH=/api/classify
VITE_API_HEALTH_PATH=/api/health
VITE_API_FEEDBACK_PATH=/api/feedback
VITE_API_HISTORY_PATH=/api/history
```

`X-Device-Id` dibuat otomatis oleh frontend (`src/core/device-id.js`) dan
disimpan di localStorage. Tombol **Hapus semua data** menghapus data lokal
sekaligus data scan perangkat di server.

Untuk deploy, lihat [`DEPLOYMENT.md`](../DEPLOYMENT.md).


