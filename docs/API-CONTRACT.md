# Kontrak API — ATSA

Dokumen ini untuk **teman backend / AI**. Frontend sudah selesai dan hanya menunggu endpoint ini.
Semua konfigurasi ada di **`js/api.js`** (tidak perlu menyentuh file lain).

---

## 1. Konfigurasi di frontend

Buka `js/api.js`, bagian `DEFAULTS`:

```js
baseUrl: "",              // isi "http://localhost:8000" atau "https://api.atsa.id"
mock: true,               // ubah ke false setelah backend siap
minConfidence: 0.7,       // di bawah ini UI menampilkan "AI kurang yakin"
timeoutMs: 15000,
endpoints: {
  classify: "/api/classify",
  history:  "/api/history",
  feedback: "/api/feedback",
  health:   "/api/health",
},
```

Bisa juga diubah dari UI: **Profil → Pengaturan pengembang**.

> Jika `baseUrl` kosong, frontend otomatis memakai mode demo (hasil contoh), walaupun `mock` dimatikan.

---

## 2. `POST /api/classify` — wajib

Menerima foto dan mengembalikan hasil klasifikasi.

**Request**

```
POST {baseUrl}/api/classify
Content-Type: multipart/form-data
field: image   (file JPG/PNG/WebP)
```

**Response sukses — `200 OK`**

```json
{
  "label": "plastik",
  "confidence": 0.95,
  "tips": "Bilas botol, lepaskan tutup, lalu pipihkan sebelum disetor.",
  "scan_id": "scan_20261127_001"
}
```

| Field        | Tipe            | Wajib | Keterangan |
|--------------|-----------------|:-----:|------------|
| `label`      | string          | ya    | Salah satu: `organik`, `plastik`, `kertas`, `kaca`, `logam`, `b3` |
| `confidence` | number          | ya    | `0..1` **atau** `0..100` (keduanya diterima) |
| `tips`       | string / array  | tidak | Kalau ada, ditampilkan sebagai langkah pertama "Cara memilah" |
| `scan_id`    | string          | tidak | Dipakai untuk feedback koreksi |

**Response gagal**

```json
{ "error": "Format gambar tidak didukung" }
```

Frontend menampilkan pesan error umum + tombol coba lagi. Status non-2xx dianggap gagal.

### Label yang dikenali

`organik` · `plastik` · `kertas` · `kaca` · `logam` · `b3`

Alias otomatis yang juga diterima (Inggris/varian model):
`plastic`, `paper`, `cardboard`, `glass`, `metal`, `aluminium`, `organic`, `hazardous`, `battery`, dll. — lihat `LABEL_ALIASES` di `js/api.js`.

Jika label tidak dikenal, UI menampilkan layar "AI kurang yakin" dengan pesan bahwa kategori belum terdaftar.

### Contoh `curl`

```bash
curl -X POST http://localhost:8000/api/classify \
  -F "image=@botol.jpg"
```

### Contoh stub FastAPI

```python
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # produksi: batasi ke domain frontend
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/classify")
async def classify(image: UploadFile = File(...)):
    # TODO: preprocess -> model.predict(image) -> mapping label
    return {
        "label": "plastik",
        "confidence": 0.95,
        "tips": "Bilas botol, lepaskan tutup, lalu pipihkan.",
        "scan_id": "scan_001",
    }
```

---

## 3. `GET /api/health` — opsional, disarankan

Dipakai tombol **Uji koneksi** di Profil.

```json
{ "status": "ok", "model": "efficientnet-b0", "version": "1.0.0" }
```

Cukup balas `200` dengan JSON apa pun.

---

## 4. `POST /api/feedback` — opsional

Untuk mengumpulkan koreksi pengguna (bagus untuk retraining model).

```json
{
  "scan_id": "scan_20261127_001",
  "correct_label": "kertas"
}
```

Balasan bebas, misalnya `{ "ok": true }`.

---

## 5. `GET /api/history` — opsional

Saat ini riwayat disimpan di `localStorage` perangkat, jadi endpoint ini belum dipakai UI.
Disiapkan kalau nanti riwayat ingin disimpan di server.

```json
[
  { "scan_id": "scan_001", "label": "plastik", "confidence": 0.95, "created_at": "2026-11-27T08:00:00Z" }
]
```

---

## 6. Hal teknis yang perlu diperhatikan

1. **CORS** — frontend biasanya dibuka dari `http://localhost:8000` (atau `127.0.0.1`). Izinkan origin tersebut.
2. **Ukuran upload** — frontend membatasi foto maksimal 15 MB.
3. **Waktu proses** — frontend menunggu maksimal 15 detik (`timeoutMs`). Kalau model lambat, naikkan nilainya.
4. **Format gambar** — JPG/PNG/WebP. Kamera mengirim JPEG.
5. **HTTPS untuk kamera** — kamera live butuh `localhost` atau HTTPS. Kalau dibuka lewat `http://IP-LAN`, frontend otomatis memakai kamera bawaan perangkat (file input).
6. **Jangan set header `Content-Type`** saat upload multipart dari frontend — browser mengisi boundary otomatis. (Sudah diurus di `js/api.js`.)
7. **Nilai confidence** — kirim `0..1` (disarankan) atau `0..100`; keduanya dinormalisasi.

---

## 7. Cara mengetes tanpa backend

1. Buka aplikasi dengan `?demo=plastik`, `?demo=low`, atau `?demo=error`.
2. Atau gunakan **Profil → Pengaturan pengembang** untuk mengisi URL dan mematikan mode demo.
3. Setelah backend jalan, cek **Profil → Uji koneksi** sampai muncul "Backend merespons dalam … ms".

Kalau ada perubahan bentuk respons, cukup sesuaikan fungsi `normalize()` di `js/api.js` — UI tidak perlu diubah.
