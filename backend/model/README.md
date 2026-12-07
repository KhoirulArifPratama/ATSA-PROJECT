# Model AI ATSA

Model klasifikasi sampah untuk endpoint `POST /api/classify`.

| Berkas | Keterangan |
|--------|------------|
| `waste_classifier.onnx` | Model MobileNetV3-Small (fp32, ±6 MB) untuk inference CPU |
| `waste_classifier.json` | Metadata: urutan kelas, preprocessing, metrik |
| `metrics.json` | Laporan evaluasi model final |
| `metrics_fp32.json` | Laporan model fp32 (sama dengan model final) |

## Hasil evaluasi

- Akurasi test: **94,79%** — 749 gambar, split 80/10/10 per kelas.
- Model terbaik: epoch 11 dari 14 (early stopping patience 4).
- Latensi inference CPU: ±3–5 ms per gambar (setelah model dimuat).

| Kelas | Precision | Recall | F1 | Support |
|-------|-----------|--------|----|---------|
| b3 | 0,9495 | 1,0000 | 0,9741 | 94 |
| kaca | 0,9541 | 0,9303 | 0,9421 | 201 |
| kertas | 0,9792 | 0,9691 | 0,9741 | 194 |
| logam | 0,8750 | 0,9211 | 0,8974 | 76 |
| organik | 0,9608 | 1,0000 | 0,9800 | 98 |
| plastik | 0,9125 | 0,8488 | 0,8795 | 86 |

Kelas paling sering tertukar: plastik ↔ kaca/logam, dan logam ↔ kertas.
Wajar karena bentuk dan warna kemasan bisa mirip.

## Kelas

Urutan output model mengikuti urutan folder dataset (alfabetis):

```
b3, kaca, kertas, logam, organik, plastik
```

Metadata JSON adalah sumber kebenaran urutan kelas; backend membacanya
saat startup.

## Asal model

- Arsitektur: MobileNetV3-Small (pretrained ImageNet, fine-tuning).
- Dataset: `NeoAivara/Waste_Classification_data` (Hugging Face, lisensi
  Apache-2.0), turunan dari *Garbage Classification Dataset* 12 kelas.
- Pemetaan kelas sumber ke kelas aplikasi:

| Kelas sumber | Kelas ATSA |
|--------------|------------|
| biological | organik |
| plastic | plastik |
| paper, cardboard | kertas |
| glass, brown-glass, green-glass, white-glass | kaca |
| metal | logam |
| battery | b3 |
| clothes, shoes, trash | tidak dipakai |

## Preprocessing

1. Konversi ke RGB.
2. Resize sisi terpendek ke `resize_size` (182 untuk input 160), bilinear.
3. Center crop `input_size × input_size` (160×160).
4. Normalisasi ImageNet (`mean`, `std` di metadata).
5. NCHW float32, batch 1.

Semua nilai ada di `waste_classifier.json` sehingga backend dan training
tidak perlu diubah bila ukuran input diganti.

## Kuantisasi

Ekspor mencoba **kuantisasi statis int8** dan mengevaluasinya. Hasilnya
akurasi turun drastis (40,19%), jadi model **fp32** yang dipakai. Ukuran
±6 MB masih ringan untuk Render. Field `quantization` di metadata mencatat
pilihan akhir.

## Fallback

Jika `waste_classifier.onnx` tidak ada atau ONNX Runtime gagal dimuat,
`app/services/classifier.py` otomatis memakai classifier demo (nama berkas
+ hash gambar). Aplikasi tetap berjalan, tetapi akurasi prediksi tidak
sesuai model.

Cek status model lewat `GET /api/health` → `model_ready`.

## Melatih ulang

Lihat [`../training/README.md`](../training/README.md).

## Lisensi

Dilatih untuk keperluan akademik. Dataset berasal dari *Garbage
Classification Dataset*; periksa lisensi sumber sebelum penggunaan
komersial.
