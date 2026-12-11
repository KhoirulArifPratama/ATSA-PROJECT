# Model AI ATSA

Model klasifikasi sampah untuk endpoint `POST /api/classify`.

| Berkas | Keterangan |
|--------|------------|
| `waste_classifier.onnx` | Model MobileNetV3-Small untuk inference CPU |
| `waste_classifier.json` | Metadata: urutan kelas, preprocessing, metrik |
| `metrics.json` | Laporan evaluasi model final |
| `metrics_fp32.json` | Laporan model fp32 (identik dengan final) |

Catatan: kuantisasi int8 pernah dicoba namun akurasinya jatuh drastis
(±17%), sehingga model final memakai **fp32**.

## Hasil evaluasi

- Akurasi test: **89,99%** — 1.329 gambar (split 80/10/10: 10.668 / 1.348 / 1.329).
- Akurasi dengan **TTA 5 crop**: **91,05%** (dipakai saat inferensi).
- Model terbaik: epoch 6 dari 8, val accuracy 90,58%.
- Latensi inference CPU: ±3–5 ms per crop; ±25 ms per gambar dengan TTA.
- Waktu latih CPU: ±1,5 jam (8 epoch, Ryzen 3 7320U, 8 thread).

| Kelas | Precision | Recall | F1 | Support |
|-------|-----------|--------|----|---------|
| b3 | 0,9479 | 0,9579 | 0,9529 | 95 |
| bukan_sampah | 0,9865 | 0,9605 | 0,9733 | 380 |
| kaca | 0,9296 | 0,8768 | 0,9024 | 211 |
| kertas | 0,8909 | 0,8596 | 0,8750 | 228 |
| logam | 0,7500 | 0,7959 | 0,7723 | 98 |
| organik | 0,9412 | 0,9796 | 0,9600 | 98 |
| plastik | 0,7773 | 0,8447 | 0,8096 | 219 |

Rata-rata makro: precision 0,8891 / recall 0,8964 / F1 0,8922.

Catatan penting:

- `bukan_sampah` recall **96,05%** → dari 380 foto non-sampah, 365 benar
  ditolak dan hanya 15 (3,9%) yang lolos sebagai sampah. Presisinya 98,65%,
  jadi sampah asli hampir tidak pernah salah dianggap "bukan sampah".
- Kelas paling sering tertukar: plastik ↔ kaca/logam, kertas → plastik, dan
  logam → plastik. Wajar karena bentuk dan warna kemasan bisa mirip.
- Dataset TACO dibagi per item (scene/crop), bukan per `image_id`, sehingga
  ada potensi kebocoran antar-split. Akurasi test bisa sedikit optimistis.

## Ambang keyakinan (`MIN_CONFIDENCE`)

Model tidak selalu menghasilkan probabilitas tinggi walau prediksinya benar.
Pada 1.329 gambar uji (tanpa TTA), **21,3%** foto yang benar tetap bernilai
di bawah 0,70 — terutama plastik (44%) dan logam (34%). Ambang 0,70 karena
itu terlalu ketat dan memunculkan "AI kurang yakin" berlebihan.

| Aturan | Foto diterima | Akurasi yang diterima |
|--------|---------------|-----------------------|
| top-1 ≥ 0,70 | 78,7% | 96,75% |
| top-1 ≥ 0,60 | 86,2% | 95,03% |
| **top-1 ≥ 0,55** | **89,3%** | **93,85%** |
| top-1 ≥ 0,50 | 92,1% | 93,38% |

Dengan TTA 5 crop pada ambang **0,55**: 88,1% foto diterima dengan akurasi
**94,96%**. Nilai ini yang dipakai (`MIN_CONFIDENCE=0.55`). Foto yang tetap
di bawah ambang tidak langsung ditolak: aplikasi menampilkan 3 kategori
teratas sebagai saran yang bisa dipilih pengguna.

TTA bisa dimatikan lewat `MODEL_TTA=0` bila ingin latensi minimum.

## Kelas

Urutan output model mengikuti urutan folder dataset (alfabetis):

```
b3, bukan_sampah, kaca, kertas, logam, organik, plastik
```

`bukan_sampah` adalah kelas validasi: model dilatih mengenali orang, hewan,
pakaian, sepatu, dan benda lain yang bukan sampah. Backend memakai kelas ini
untuk membalas `status: not_waste` (lihat `docs/API-CONTRACT.md`).

Metadata JSON adalah sumber kebenaran urutan kelas; backend membacanya
saat startup.

## Asal model

- Arsitektur: MobileNetV3-Small (pretrained ImageNet, fine-tuning).
- Dataset: 13.345 gambar dari beberapa sumber publik:

| Sumber | Jumlah | Peran |
|--------|--------|-------|
| `NeoAivara/Waste_Classification_data` | 7.516 | 6 kelas sampah dasar |
| `RandyHuynh5815/TACO-Waste-Recognition` | 2.125 item | sampah dunia nyata/berserakan |
| `clip-benchmark/wds_voc2007` | 2.500 | negatif: orang, hewan, kendaraan, benda |
| `HengJi/human_faces` | 100 | negatif: wajah manusia |
| Negatif pakaian/sepatu (dari dataset dasar) | 1.200 | negatif: tekstil |
| `edwinpalegre/trashnet_enhanced` + TACO tambahan | ±740 | sampah real-world tambahan (TrashNet & TACO More) |

- Pemetaan kelas sumber ke kelas aplikasi:

| Kelas sumber | Kelas ATSA |
|--------------|------------|
| biological | organik |
| plastic | plastik |
| paper, cardboard | kertas |
| glass, brown-glass, green-glass, white-glass | kaca |
| metal | logam |
| battery | b3 |
| clothes, shoes (negatif tekstil) | bukan_sampah |
| orang, hewan, benda dari VOC/faces | bukan_sampah |

## Preprocessing

1. Konversi ke RGB.
2. Resize sisi terpendek ke `resize_size` (182 untuk input 160), bilinear.
3. Center crop `input_size × input_size` (160×160).
4. Normalisasi ImageNet (`mean`, `std` di metadata).
5. NCHW float32, batch 1.

Semua nilai ada di `waste_classifier.json` sehingga backend dan training
tidak perlu diubah bila ukuran input diganti.

## Kuantisasi

Ekspor mencoba **kuantisasi statis int8** dan mengevaluasinya. Model int8
hanya dipakai bila akurasinya turun ≤1 poin persen dari fp32; jika tidak,
model fp32 yang dipakai. Field `quantization` di metadata mencatat pilihan
akhir untuk model ini.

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
Classification Dataset*, TACO, Pascal VOC, dan data wajah publik; periksa
lisensi sumber sebelum penggunaan komersial.
