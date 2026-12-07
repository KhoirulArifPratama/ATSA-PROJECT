# Training model ATSA

Skrip untuk menyiapkan dataset, melatih, dan mengekspor model ONNX yang
dipakai backend.

## 1. Instal dependensi training

Dari folder `backend`:

```bash
pip install -r requirements-train.txt
```

## 2. Siapkan dataset

```bash
python training/prepare_dataset.py
```

Dataset diunduh dari Hugging Face (`NeoAivara/Waste_Classification_data`),
difilter ke 6 kelas aplikasi, lalu disimpan sebagai folder ImageFolder di
`training/data/` dengan split 80/10/10.

## 3. Latih model

```bash
python training/train.py \
  --arch mobilenet_v3_small \
  --image-size 160 \
  --epochs 14 \
  --batch-size 32 \
  --patience 4
```

Output:

- `training/checkpoints/best.pt`
- `training/checkpoints/metrics.json`

Latih di CPU juga bisa; gunakan `--threads` sesuai jumlah core.

## 4. Ekspor ke ONNX

```bash
python training/export_onnx.py
```

Output:

- `model/waste_classifier.onnx` (dipakai backend)
- `model/waste_classifier.json`
- `model/metrics.json`
- `model/metrics_fp32.json`

Skrip mengekspor fp32 lalu mencoba kuantisasi statis int8. Model int8
hanya dipakai bila akurasinya turun <= 1 poin persen; jika tidak, model
fp32 dipakai. Field `quantization` di metadata mencatat pilihan akhir.

## 5. Uji

Verifikasi cepat tanpa server (memakai jalur `classifier.predict` yang sama
dengan API):

```bash
python training/verify_model.py --per-class 8
```

Lalu jalankan backend:

```bash
uvicorn app.main:app --reload --port 8000
```

`GET /api/health` harus menampilkan `"model_ready": true` dan
`"model_framework": "onnxruntime"`. Lalu uji `POST /api/classify` dengan
foto asli.

## Hasil latihan referensi

- Dataset: 7.516 gambar (6.018 train / 749 val / 749 test).
- Arsitektur: MobileNetV3-Small, input 160×160.
- Model terbaik: epoch 11, val accuracy 94,93%.
- **Akurasi test: 94,79%** (749 gambar).
- Waktu latih CPU: ±49 menit (14 epoch, Ryzen 3 7320U).
- Kuantisasi int8 statis diuji dan ditolak karena akurasi turun ke 40,19%;
  model final memakai fp32 (±6 MB).

## Catatan

- `training/data/` dan `training/checkpoints/` tidak di-commit.
- Model final `model/waste_classifier.onnx` ikut di-commit agar deploy
  tidak perlu melatih ulang.
- Dataset sumber memiliki lisensi akademik; cek sebelum penggunaan
  komersial.
