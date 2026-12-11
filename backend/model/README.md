# Model AI ATSA

Model klasifikasi sampah untuk endpoint `POST /api/classify`.

| Berkas | Keterangan |
|--------|------------|
| `waste_classifier.onnx` | Model MobileNetV3-Small untuk inference CPU |
| `waste_classifier.json` | Metadata: urutan kelas, preprocessing, metrik |
| `metrics.json` | Laporan evaluasi model final |
| `metrics_fp32.json` | Laporan model fp32 (identik dengan final) |

Versi metadata: **2.2.0**. Model dilatih pada data yang menyertakan foto
sampah dunia nyata di lingkungan TPA (*RealWaste*), sehingga lebih tahan
terhadap foto sampah **berserakan dan bercampur**.

Catatan: kuantisasi int8 pernah dicoba namun akurasinya jatuh drastis
(±17%), sehingga model final memakai **fp32**.

## Hasil evaluasi

- Akurasi test: **89,50%** — 1.723 gambar (split 80/10/10: 13.819 / 1.742 / 1.723).
- Akurasi dengan **TTA 5 crop**: **90,71%** (dipakai saat inferensi).
- Model terbaik: hasil *fine-tune* dari model sebelumnya, epoch 4 dari 4,
  val accuracy 90,47%.
- Latensi inference CPU: ±3–5 ms per crop; ±26 ms per gambar dengan TTA.
- Waktu latih CPU: ±30 menit untuk fine-tune 4 epoch (Ryzen 3 7320U, 8 thread).

| Kelas | Precision | Recall | F1 | Support |
|-------|-----------|--------|----|---------|
| b3 | 0,9286 | 0,9579 | 0,9430 | 95 |
| bukan_sampah | 0,9786 | 0,9632 | 0,9708 | 380 |
| kaca | 0,9522 | 0,8656 | 0,9068 | 253 |
| kertas | 0,9029 | 0,8611 | 0,8815 | 324 |
| logam | 0,7749 | 0,8362 | 0,8043 | 177 |
| organik | 0,9223 | 0,9727 | 0,9468 | 183 |
| plastik | 0,7957 | 0,8392 | 0,8169 | 311 |

Rata-rata makro: precision 0,8936 / recall 0,8994 / F1 0,8957.

## Akurasi per jenis foto

Foto close-up studio mudah dikenali; foto sampah nyata yang berserakan jauh
lebih sulit. Perbandingan sebelum dan sesudah penambahan data *RealWaste*:

| Kelompok foto | Jumlah | Sebelum | Sesudah |
|---------------|--------|---------|---------|
| Close-up (studio) | 1.129 | 94,95% | **95,48%** |
| RealWaste (foto asli TPA) | 394 | 50,00% | **89,34%** |
| TACO scene (banyak objek berserakan) | 118 | 66,95% | 65,25% |
| TACO crop (satu objek di lingkungan nyata) | 82 | 69,51% | 68,29% |
| **Total** | **1.723** | 81,54% | **90,71%** |

Peningkatan terbesar ada pada foto sampah dunia nyata/berantakan (RealWaste
**+39,34** poin). TACO scene turun tipis karena sebagian objeknya sulit
dipetakan ke satu kelas aplikasi; model lebih memilih kelas yang dominan.

Catatan penting:

- `bukan_sampah` recall **96,32%** → dari 380 foto non-sampah, 366 benar
  ditolak dan hanya 14 (3,7%) yang lolos sebagai sampah. Presisinya 97,86%,
  jadi sampah asli hampir tidak pernah salah dianggap "bukan sampah".
- Kelas paling sering tertukar: plastik ↔ kaca/logam, kertas → plastik, dan
  logam → plastik. Wajar karena bentuk dan warna kemasan bisa mirip.
- Dataset TACO dibagi per item (scene/crop), bukan per `image_id`, sehingga
  ada potensi kebocoran antar-split. Akurasi test bisa sedikit optimistis.

## Ambang keyakinan (`MIN_CONFIDENCE`)

Model tidak selalu menghasilkan probabilitas tinggi walau prediksinya benar.
Ambang 0,70 terbukti terlalu ketat: pada model sebelumnya 21,3% prediksi benar
bernilai di bawah 0,70, sehingga "AI kurang yakin" muncul berlebihan.

Pada model ini (TTA 5 crop, 1.723 gambar):

| Aturan | Foto diterima | Akurasi yang diterima |
|--------|---------------|-----------------------|
| top-1 ≥ 0,70 | 78,2% | 97,77% |
| top-1 ≥ 0,65 | 82,1% | 96,96% |
| top-1 ≥ 0,60 | 84,7% | 96,16% |
| **top-1 ≥ 0,55** | **88,3%** | **95,07%** |
| top-1 ≥ 0,50 | 91,7% | 94,18% |

Nilai yang dipakai: **`MIN_CONFIDENCE=0.55`**. Foto yang tetap di bawah
ambang tidak langsung ditolak: aplikasi menampilkan 3 kategori teratas
sebagai saran yang bisa dipilih pengguna.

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
- Dataset: 17.284 gambar dari beberapa sumber publik:

| Sumber | Jumlah | Peran |
|--------|--------|-------|
| `NeoAivara/Waste_Classification_data` | 7.516 | 6 kelas sampah dasar |
| `RandyHuynh5815/TACO-Waste-Recognition` | 2.125 item | sampah dunia nyata/berserakan |
| `shahzaibvohra/realwaste` | 3.939 | foto sampah asli di TPA/landfill (CC-BY-4.0) |
| `clip-benchmark/wds_voc2007` | 2.500 | negatif: orang, hewan, kendaraan, benda |
| `HengJi/human_faces` | 100 | negatif: wajah manusia |
| Negatif pakaian/sepatu (dari dataset dasar) | 1.200 | negatif: tekstil |
| `edwinpalegre/trashnet_enhanced` + TACO tambahan | ±740 | sampah real-world tambahan (TrashNet & TACO More) |

- Pemetaan kelas sumber ke kelas aplikasi:

| Kelas sumber | Kelas ATSA |
|--------------|------------|
| biological, Food Organics, Vegetation | organik |
| plastic | plastik |
| paper, cardboard, Paper, Cardboard | kertas |
| glass, brown-glass, green-glass, white-glass, Glass | kaca |
| metal, Metal | logam |
| battery | b3 |
| clothes, shoes (negatif tekstil) | bukan_sampah |
| orang, hewan, benda dari VOC/faces | bukan_sampah |

`Miscellaneous Trash` dan `Textile Trash` dari RealWaste dilewati karena
tidak ada padanannya di 7 kelas aplikasi.

## Preprocessing

1. Konversi ke RGB.
2. Resize sisi terpendek ke `resize_size` (182 untuk input 160), bilinear.
3. Center crop `input_size × input_size` (160×160).
4. Normalisasi ImageNet (`mean`, `std` di metadata).
5. NCHW float32, batch 1.

Saat inferensi, 5 crop diuji dan probabilitasnya dirata-rata (TTA): center,
flip horizontal, zoom 0,86, zoom bagian atas, dan full-frame.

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
Classification Dataset*, TACO, Pascal VOC, TrashNet, RealWaste (CC-BY-4.0),
dan data wajah publik; periksa lisensi sumber sebelum penggunaan komersial.
