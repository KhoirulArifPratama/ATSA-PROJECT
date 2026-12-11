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

### 2b. Tambah foto sampah dunia nyata (RealWaste)

```bash
python training/add_realwaste.py
```

Menambahkan ±3.900 foto sampah yang diambil di lingkungan TPA/landfill
(`shahzaibvohra/realwaste`, CC-BY-4.0) ke `training/data/{train,val,test}`.
Tujuannya agar model mengenali sampah yang **berserakan dan bercampur**,
bukan hanya foto studio satu objek. Pemetaan kelas:

| RealWaste | Kelas aplikasi |
|-----------|----------------|
| Food Organics, Vegetation | organik |
| Paper, Cardboard | kertas |
| Plastic | plastik |
| Glass | kaca |
| Metal | logam |

`Miscellaneous Trash` dan `Textile Trash` dilewati (tidak ada padanannya).
Skrip idempoten: berkas yang sudah ada tidak ditimpa.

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

### Fine-tune dari model terbaik

Untuk menambah data baru tanpa melatih dari nol:

```bash
python training/train.py \
  --resume training/checkpoints/best.pt \
  --image-size 160 \
  --epochs 3 \
  --lr 1.5e-4 \
  --patience 2 \
  --out training/checkpoints_finetune
```

Gunakan `--out` berbeda agar `checkpoints/best.pt` lama tetap tersimpan
sebagai pembanding.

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

Untuk mengukur akurasi per jenis foto (close-up vs berserakan vs TPA):

```bash
python training/evaluate_groups.py
```

Lalu jalankan backend:

```bash
uvicorn app.main:app --reload --port 8000
```

`GET /api/health` harus menampilkan `"model_ready": true` dan
`"model_framework": "onnxruntime"`. Lalu uji `POST /api/classify` dengan
foto asli.

## Hasil latihan referensi

- Dataset: 17.284 gambar (13.819 train / 1.742 val / 1.723 test), termasuk
  3.939 foto RealWaste (TPA).
- Arsitektur: MobileNetV3-Small, input 160×160.
- Model awal: MobileNetV3 terlatih, epoch 6, val accuracy 90,58%.
- Fine-tune 4 epoch (LR 1,5e-4, `--resume`): model terbaik epoch 4,
  val accuracy 90,47%.
- **Akurasi test: 89,50%** tanpa TTA; **90,71%** dengan TTA 5 crop
  (1.723 gambar).
- Per jenis foto (TTA): close-up 95,48%, RealWaste 89,34%, TACO scene
  65,25%, TACO crop 68,29%.
- Waktu fine-tune CPU: ±30 menit (4 epoch, Ryzen 3 7320U, 8 thread).
- Kuantisasi int8 statis diuji dan ditolak karena akurasi turun ke 40,19%;
  model final memakai fp32 (±6 MB).

## Catatan

- `training/data/`, `training/checkpoints/`, dan
  `training/checkpoints_finetune/` tidak di-commit.
- Model final `model/waste_classifier.onnx` ikut di-commit agar deploy
  tidak perlu melatih ulang.
- Dataset sumber memiliki lisensi akademik; cek sebelum penggunaan
  komersial.
