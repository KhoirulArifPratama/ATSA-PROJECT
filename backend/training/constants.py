"""Konstanta bersama untuk pipeline training ATSA.

Dipisah agar urutan kelas, normalisasi, dan pemetaan label tidak berbeda
antara prepare_dataset.py, train.py, dan export_onnx.py.

Urutan ``CLASSES`` HARUS sama dengan urutan folder ImageFolder (alfabetis).
"""

from __future__ import annotations

# Kelas aplikasi (6 kategori) + kelas validasi "bukan sampah".
# Urutan alfabetis: "b3" < "bukan_sampah" < "kaca" ...
CLASSES = (
    "b3",
    "bukan_sampah",
    "kaca",
    "kertas",
    "logam",
    "organik",
    "plastik",
)

# Enam kategori yang tampil di UI (tanpa kelas validasi).
WASTE_CLASSES = ("b3", "kaca", "kertas", "logam", "organik", "plastik")

NON_WASTE_CLASS = "bukan_sampah"

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)

# Dataset dasar: 12 kelas -> 6 kategori ATSA.
BASE_DATASET = "NeoAivara/Waste_Classification_data"
BASE_LABEL_MAP = {
    "biological": "organik",
    "plastic": "plastik",
    "paper": "kertas",
    "cardboard": "kertas",
    "glass": "kaca",
    "brown-glass": "kaca",
    "green-glass": "kaca",
    "white-glass": "kaca",
    "metal": "logam",
    "battery": "b3",
}

# Kelas sumber yang dipakai sebagai contoh "bukan sampah" (benda utuh,
# bukan sampah): pakaian dan sepatu.
BASE_NEGATIVE_LABELS = ("clothes", "shoes")

# TACO (Trash Annotations in Context) berisi foto sampah di dunia nyata,
# termasuk tumpukan/berantakan. Nama kelas TACO -> kelas ATSA.
TACO_DATASET = "RandyHuynh5815/TACO-Waste-Recognition"

TACO_NAME_MAP = {
    # Logam
    "aluminium foil": "logam",
    "metal bottle cap": "logam",
    "food can": "logam",
    "drink can": "logam",
    "metal lid": "logam",
    "pop tab": "logam",
    "scrap metal": "logam",
    # B3
    "battery": "b3",
    "aerosol": "b3",
    # Kaca
    "glass bottle": "kaca",
    "broken glass": "kaca",
    "glass cup": "kaca",
    "glass jar": "kaca",
    # Kertas
    "toilet tube": "kertas",
    "other carton": "kertas",
    "egg carton": "kertas",
    "drink carton": "kertas",
    "corrugated carton": "kertas",
    "meal carton": "kertas",
    "pizza box": "kertas",
    "paper cup": "kertas",
    "magazine paper": "kertas",
    "tissues": "kertas",
    "wrapping paper": "kertas",
    "normal paper": "kertas",
    "paper bag": "kertas",
    "paper straw": "kertas",
    # Plastik
    "other plastic bottle": "plastik",
    "clear plastic bottle": "plastik",
    "plastic bottle cap": "plastik",
    "disposable plastic cup": "plastik",
    "foam cup": "plastik",
    "other plastic cup": "plastik",
    "plastic lid": "plastik",
    "other plastic": "plastik",
    "plastified paper bag": "plastik",
    "plastic film": "plastik",
    "six pack rings": "plastik",
    "garbage bag": "plastik",
    "other plastic wrapper": "plastik",
    "single-use carrier bag": "plastik",
    "polypropylene bag": "plastik",
    "crisp packet": "plastik",
    "spread tub": "plastik",
    "tupperware": "plastik",
    "disposable food container": "plastik",
    "foam food container": "plastik",
    "other plastic container": "plastik",
    "plastic glooves": "plastik",
    "plastic utensils": "plastik",
    "squeezable tube": "plastik",
    "plastic straw": "plastik",
    "styrofoam piece": "plastik",
    # Organik
    "food waste": "organik",
}

# Supercategory cadangan bila nama spesifik tidak ada di peta.
TACO_SUPERCATEGORY_MAP = {
    "food waste": "organik",
    "scrap metal": "logam",
    "battery": "b3",
    "broken glass": "kaca",
}

# Negatif dari Pascal VOC 2007 (webdataset). Semua kelas kecuali "bottle"
# dipakai sebagai contoh bukan sampah (orang, hewan, kendaraan, benda).
VOC_DATASET = "clip-benchmark/wds_voc2007"
VOC_EXCLUDED_CLASSES = {"bottle"}

# Wajah manusia (foto close-up) sebagai negatif tambahan.
FACES_DATASET = "HengJi/human_faces"

# TrashNet enhanced (real-world waste photos, 7 classes).
TRASHNET_DATASET = "edwinpalegre/trashnet_enhanced"
TRASHNET_LABEL_MAP = {
    "biodegradable": "organik",
    "cardboard": "kertas",
    "glass": "kaca",
    "metal": "logam",
    "paper": "kertas",
    "plastic": "plastik",
    # "trash" sengaja dilewati (campuran ambigu).
}


def map_taco_category(name: str, supercategory: str = "") -> str | None:
    """Petakan kategori TACO ke kelas ATSA. None = tidak dipakai."""
    key = (name or "").strip().lower()
    if key in TACO_NAME_MAP:
        return TACO_NAME_MAP[key]

    sup = (supercategory or "").strip().lower()
    if sup in TACO_SUPERCATEGORY_MAP:
        return TACO_SUPERCATEGORY_MAP[sup]

    return None
