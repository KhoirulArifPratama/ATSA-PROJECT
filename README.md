# ATSA — Frontend AI Trash Sorting Assistant

**Repo ini hanya berisi frontend.** Model AI dan backend diisi oleh tim lain.

## Struktur folder (Vite + Vanilla ES Modules)

```
atsa/
├─ index.html              • Shell minimal; hanya <div id="app"></app> & <script src="/src/main.js">
├─ package.json            • Vite, npm scripts dev/build/preview
├─ vite.config.js          • Alias @ → src/, port 5173, base "./"
├─ .env.example            • Konfigurasi environment (API base URL, mock, confidence)
├─ .gitignore
├─ .editorconfig
├─ jsconfig.json
├─ public/
│  ├─ favicon.svg
│  ├─ icons/
│  │   └─ icon.svg         • SVG sprite (dibuang ke src/ui/icons.js saat build)
│  └─ manifest.webmanifest • PWA manifest
├─ src/
│  ├─ app.js               • Global listener (click data-go/pick, QA ?layar=), Escape shortcut,
│  •                                   inisialisasi tema, start QA params.
│  ├─ main.js              • Masuk titik; renderShell → createRouter → start().
│  ├─ config/
│  │  ├─ api.config.js     • Aksesor config (baseUrl, mock, endpoints) + isMockMode(), update(), reset()
│  │  ├─ env.js            • Baca .env dengan nilai fallback aman
│  │  ├─ navigation.js     • Daftar tab navigasi (home, guide, source, history, profile)
│  │  ├─ upload.js         • Batas & validasi berkas (max 15 MB, accept image/*)
│  │  └─ config.js         (tidak digunakan; konfigurasi melalui .env)
│  ├─ core/
│  │  ├─ dom.js            • Helper $, $$, escapeHtml, setIcon, delegate, prefersReducedMotion, vibrate
│  │  ├─ navigation.js     • setNavigator(fn), navigate(route, params)
│  │  ├─ router.js        • createRouter({root, pages, defaultRoute, onChange})
│  │  ├─ scan-state.js    • state file: file, previewUrl, lastResult, failure
│  │  ├─ storage.js       • localStorage dengan prefix "atsa." (migrasi otomatis dari "ecoscan.")
│  │  └─ service-worker.js (tidak digunakan di build ini)
│  ├─ data/
│  │  ├─ app.data.js       • appInfo, pitchContent, homeContent (teks statis, tidak hardcode di component)
│  │  ├─ categories.data.js• Master data 6 kategori (name, icon, color, tint, bin, examples, how, fact, avoid)
│  │  ├─ levels.data.js   • Tingkat gamifikasi & resolveLevel(points)
│  │  ├─ tips.data.js     • dailyTips, photoTips, loadingSteps
│  │  └─ utils/
│  │      ├─ date.js       • formatDateTime, dayKey, yesterdayKey, dailyIndex
│  │      ├─ text.js       • initialOf, truncate
│  │      ├─ hash.js      • hashString (untuk deterministik mock)
│  │      └─ image.js     • makeThumbnail(source, size, quality)
│  ├─ services/
│  │  ├─ theme.service.js • initTheme, setTheme, toggleTheme, isDarkTheme
│  │  ├─ preference.service.js • getName, setName, displayName, getHaptic, setHaptic, haptic, clearProfile
│  │  ├─ api.client.js    • request(path, options), postJson, postImage, get
│  │  ├─ classification.service.js • LABEL_ALIASES, normalizeResponse, mockClassify, classify,
│  │  •   sendFeedback, fetchRemoteHistory, checkHealth, getMinConfidence, isMockMode
│  │  ├─ camera.service.js • CameraController (start, stop, flip, toggleTorch, capture)
│  │  ├─ history.service.js • getStats, getHistory, recordScan, getComposition, clearHistory,
│  │  •   getMinConfidence, isMockMode, categoryOrder
│  │  └─ share.service.js • shareResult({category, confidence}) → "shared"/"copied"/"cancelled"
│  ├─ styles/
│  │  ├─ index.css          • @import urutan: tokens → layout → components → home → pages → flow → nav → responsive
│  │  ├─ tokens.css         • :root variables (warna, radius, jarak, font)
│  │  ├─ layout.css         • Kerangka aplikasi (stage, pitch, app, app-inner, screen)
│  │  ├─ components.css     • Tombol, kartu, chip, list, accordion, empty state
│  │  ├─ home.css           • Stile khusus layar Beranda
│  │  ├─ pages.css          • Panduan, Riwayat, Profil
│  │  ├─ flow.css           • Alur pindai (sumber, kamera, pratinjau, loading, hasil, gagal)
│  │  ├─ nav.css            • Navigasi floating, toast, ikon
│  │  └─ responsive.css     • Media queries (380px, 1023px, prefer-reduced-motion)
│  ├─ ui/
│  │  ├─ icons.js           • sprite string + icon(name, className), setIcon
│  │  ├─ shell.js           • renderShell(mount) → stage + pitch + app-inner + nav + toast-wrap
│  │  ├─ toast.js           • showToast(message, type)
│  │  ├─ file-picker.js   • pickImage({capture}) → Promise<File|null>, validateImageFile
│  │  └─ components.js      • topBar, pageHead, emptyState, historyItem
│  ├─ pages/
│  │  ├─ home/
│  │  │   └─ index.js      • {id:'home', title:'Beranda', render, mount}
│  │  ├─ source/
│  │  │   └─ index.js
│  │  ├─ camera/
│  │  │   └─ index.js
│  │  ├─ preview/
│  │  │   └─ index.js
│  │  ├─ loading/
│  │  │   └─ index.js
│  │  ├─ result/
│  │  │   └─ index.js
│  │  ├─ fail/
│  │  │   └─ index.js
│  │  ├─ guide/
│  │  │   └─ index.js
│  │  ├─ history/
│  │  │   └─ index.js
│  │  └─ profile/
│  │      └─ index.js
│  └─ utils/
│     ├─ date.js
│     ├─ text.js
│     ├─ hash.js
│     └─ image.js
├─ docs/
│  └─ API-CONTRACT.md      • Kontrak lengkap untuk teman backend/AI
└─ README.md               • File ini
```

## Cara menjalankan

```bash
# Instal dependensi
npm install

# Jalankan server pengembangan (Vite, port 5173)
npm run dev

# Build untuk produksi
npm run build

# Preview build lokal
npm run preview
```

- **Dev server**: `http://localhost:5173` (atau `127.0.0.1:5173`).
- **Bangunan**: `dist/` dengan `base "./"`, siap dideploy ke hosting statis manapun.
- **Kamera live**: butuh `http://localhost` atau `https://`. Bukan `http://IP-LAN` karena browser memblokir kamera di konteks tidak aman. Di HTTP biasa, kamera otomatis ke fallback kamera bawaan.

## Konfigurasi API & Backend

Tidak ada URL yang disembunyikan di kode komponen. Semua konfigurasi melalui **`.env`** di root project:

```env
# Alamat backend (kosongkan untuk mode demo)
VITE_API_BASE_URL=https://api.atsa.id

# true = hasil contoh tanpa memanggil server
# false = kirim foto ke backend
VITE_USE_MOCK=true

# Batas bawah keyakinan AI (0..1); di bawah ini → layar "AI kurang yakin"
VITE_MIN_CONFIDENCE=0.7

# Batas waktu request (ms)
VITE_API_TIMEOUT_MS=15000

# Path endpoint (bisa diubah tanpa menyentuh kode)
VITE_API_CLASSIFY_PATH=/api/classify
VITE_API_HEALTH_PATH=/api/health
VITE_API_FEEDBACK_PATH=/api/feedback
VITE_API_HISTORY_PATH=/api/history
```

**Precedence konfigurasi:**

1. Default dari `.env` (dilihat via `envConfig` di `src/config/env.js`).
2. Atau di **localStorage** (diketahui melalui `apiConfig` di `src/config/api.config.js`). Pengguna bisa mengubah di **Profil → Pengaturan pengembang**.
3. `isMockMode()` true ketika `mock` menyetel true **atau** `baseUrl` kosong.
4. `getApiConfig()` menggabungkan default + override localStorage.
5. `updateApiConfig(patch)` dan `resetApiConfig()` diedit dari halaman Profil.

**Endoint yang harus disediakan backend:**

| Metode | Endpoint              | Deskripsi |
|--------|----------------------|-----------|
| POST   | `/api/classify`      | `multipart/form-data`, field `image` → `{ label, confidence, tips?, scanId? }` |
| GET    | `/api/health`        | Cek koneksi → `{ ok, ms?, raw? }` |
| POST   | `/api/feedback`      | `{ scan_id, correct_label }` (opsional) |
| GET    | `/api/history`       | Riwayat pindaian (opsional) |

Lihat **`docs/API-CONTRACT.md`** untuk kontrak lengkap beserta contoh stub FastAPI.

## QA shortcuts (via URL query)

Tambahkan parameter di akhir URL untuk pengujian cepat tanpa perlu interaksi:

| URL | Efek |
|-----|------|
| `?demo=plastik` | Paksa kategori Plastik |
| `?demo=low` | Simulasi "AI kurang yakin" (confidence ~0.48) |
| `?demo=error` | Simulasi gagal koneksi |
| `?delay=4000` | Percepat/lambatkan animasi loading (ms) |
| `?layar=hasil` | Buka layar Hasil terakhir (jika ada riwayat) |
| `?layar=kurang-yakin` | Buka layar "AI kurang yakin" |
| `?layar=panduan` | Buka tab Panduan |
| `?layar=riwayat` | Buka tab Riwayat |
| `?layar=profil` | Buka tab Profil (tidak ada di desain lama, tapi didukung) |

Kategori lain juga bisa dipaksa: `?demo=organik`, `kertas`, `kaca`, `logam`, `b3`.

## Fitur utama

- **10 layar**: Beranda, Pilih Sumber, Kamera live, Pratinjau, Memuat, Hasil, AI Kurang Yakin, Panduan, Riwayat, Profil.
- **Kamera live** + fallback kamera bawaan (HTTP/HTTPS).
- **Torch** (jika didukung hardware).
- **Flip kamera** (user/environment).
- **Animasi scan** dengan progres 4 tahapan.
- **Confidence ring** animasi saat klasifikasi selesai.
- **Gamifikasi**: level/poin (10 poin per pindaian).
- **Tema gelap/terang** dengan preferensi tersimpan.
- **Getaran** (haptic) saat memindai (bisa dinonaktifkan).
- **Riwayat** (maks 40 entry, disimpan localStorage, thumbnail kecil).
- **Panduan pencarian** berdasarkan nama sampah, contoh, cara memilah, fakta, & hindari.
- **Bagikan hasil** via Web Share API / clipboard.
- **Toast notifikasi** dengan animasi masuk/keluar.
- **Responsive**: desktop (panel presentasi kiri) hingga seluler 360px.
- **Dark mode** dengan `prefers-color-scheme`.
- **Prefer reduced motion** menghilangkan animasi ribbon.
- **PWA**: manifest & icons, bisa ditambang ke home screen.
- **Alias `@`** di `import path` untuk menghindari `../../..`.

## Untuk tim backend/AI

1. Baca **`docs/API-CONTRACT.md`**.
2. Isi `VITE_API_BASE_URL` di `.env` (atau biarkan kosong untuk mode demo).
3. Atur `VITE_USE_MOCK=false` setelah backend siap.
4. Pastikan endpoint `POST /api/classify` menerima `multipart/form-data` dengan field `image` dan mengembalikan JSON `{label, confidence, tips?, scanId?}`.
5. Gunakan tombol **Uji koneksi** di halaman **Profil** untuk mengecek konekksi.
6. Mode demo bisa dimatikan lewat tombol di Profil setelah base URL diisi.

## Catatan teknis

- Foto asli **tidak** diunggah ke perangkat saat mode demo; hanya thumbnail kecil (160px) yang disimpan di `localStorage` untuk riwayat.
- Semua data (nama, riwayat, poin, tema) tersimpan di `localStorage` dengan prefix `atsa.`. Data lama dari prefix `ecoscan.` dimigrasikan otomatis saat pertama kali dibuka.
- Tidak ada sistem login/akun; setiap perangkat memiliki instansi sendiri.
- Ingin bundel ke APK? Gunakan Capacitor: `npx cap add android` lalu build.
- Struktur ini dirancang supaya **tim UI/UX** bisa memperbaiki/menambah halaman tanpa menyentuh konfigurasi AI; hanya isi data di `src/data/` dan menambahkan halaman baru di `src/pages/`.