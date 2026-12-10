"""Pemetaan label AI <-> kode kategori database <-> id kategori frontend.

Frontend (src/data/categories.data.js) memakai id: organik, plastik,
kertas, kaca, logam, b3. Database memakai kode: ORGANIC, PLASTIC,
PAPER, GLASS, METAL, B3. Modul ini adalah satu-satunya tempat
menerjemahkan keduanya supaya respons API konsisten.
"""

from dataclasses import dataclass

# Kelas validasi khusus: objek terdeteksi tetapi bukan sampah (orang,
# hewan, benda utuh). Tidak punya kategori/tempat sampah di UI.
NON_WASTE_LABEL = "bukan_sampah"


@dataclass(frozen=True)
class CategoryMeta:
    label: str
    code: str
    name: str
    bin_color: str
    bin_type: str
    examples: str
    how_to_sort: str
    fun_fact: str
    color_hex: str


# Data master kategori. Dipakai oleh seed database dan fallback API.
CATEGORY_DATA = (
    {
        "code": "ORGANIC",
        "label": "organik",
        "name": "Organik",
        "bin_color": "Hijau",
        "bin_type": "Organik",
        "examples": "Sisa makanan, daun kering, kulit buah",
        "how_to_sort": (
            "Pisahkan sampah organik dari plastik dan bahan anorganik. "
            "Sampah dapat diolah menjadi kompos."
        ),
        "fun_fact": "Sampah organik dapat diolah menjadi pupuk kompos.",
        "color_hex": "#16A34A",
    },
    {
        "code": "PLASTIC",
        "label": "plastik",
        "name": "Plastik",
        "bin_color": "Kuning",
        "bin_type": "Anorganik",
        "examples": "Botol plastik, kemasan makanan, gelas plastik",
        "how_to_sort": (
            "Kosongkan isi kemasan, bilas jika diperlukan, lalu pisahkan "
            "berdasarkan jenis plastik."
        ),
        "fun_fact": "Botol plastik tertentu dapat didaur ulang menjadi produk baru.",
        "color_hex": "#EAB308",
    },
    {
        "code": "PAPER",
        "label": "kertas",
        "name": "Kertas",
        "bin_color": "Biru",
        "bin_type": "Anorganik",
        "examples": "Kardus, koran, kertas bekas",
        "how_to_sort": (
            "Pisahkan kertas dari sampah basah dan minyak agar kualitas "
            "daur ulang tetap baik."
        ),
        "fun_fact": "Kertas bekas dapat diolah kembali menjadi kertas daur ulang.",
        "color_hex": "#2563EB",
    },
    {
        "code": "GLASS",
        "label": "kaca",
        "name": "Kaca",
        "bin_color": "Putih",
        "bin_type": "Anorganik",
        "examples": "Botol kaca, toples kaca, pecahan kaca",
        "how_to_sort": (
            "Pisahkan kaca dari sampah lainnya. Bungkus pecahan kaca dengan "
            "aman sebelum dibuang."
        ),
        "fun_fact": "Kaca dapat didaur ulang tanpa kehilangan kualitas materialnya.",
        "color_hex": "#F3F4F6",
    },
    {
        "code": "METAL",
        "label": "logam",
        "name": "Logam",
        "bin_color": "Abu-abu",
        "bin_type": "Anorganik",
        "examples": "Kaleng minuman, kaleng makanan, besi",
        "how_to_sort": (
            "Pisahkan kaleng dan logam dari sampah lainnya. Bersihkan sisa "
            "makanan jika memungkinkan."
        ),
        "fun_fact": "Aluminium dapat didaur ulang berulang kali.",
        "color_hex": "#6B7280",
    },
    {
        "code": "B3",
        "label": "b3",
        "name": "B3 / Berbahaya",
        "bin_color": "Merah",
        "bin_type": "B3",
        "examples": "Baterai bekas, lampu neon, obat kedaluwarsa, cat, aerosol",
        "how_to_sort": (
            "Jangan buang ke tempat sampah biasa. Simpan dalam wadah tertutup "
            "dan serahkan ke drop box B3 atau fasilitas pengelolaan limbah."
        ),
        "fun_fact": "Satu baterai bekas dapat mencemari air dan tanah di sekitarnya.",
        "color_hex": "#E2483D",
    },
)

CATEGORIES = {
    item["label"]: CategoryMeta(
        label=item["label"],
        code=item["code"],
        name=item["name"],
        bin_color=item["bin_color"],
        bin_type=item["bin_type"],
        examples=item["examples"],
        how_to_sort=item["how_to_sort"],
        fun_fact=item["fun_fact"],
        color_hex=item["color_hex"],
    )
    for item in CATEGORY_DATA
}

# Urutan tetap supaya hasil klasifikasi demo deterministik.
LABEL_ORDER = tuple(CATEGORIES)

# Alias label dari model (Inggris / varian lain) -> id kategori frontend.
ALIASES = {
    # Organik
    "organik": "organik",
    "organic": "organik",
    "organics": "organik",
    "compost": "organik",
    "food": "organik",
    "food_waste": "organik",
    "sisa_makanan": "organik",
    # Plastik
    "plastik": "plastik",
    "plastic": "plastik",
    "plastics": "plastik",
    "bottle": "plastik",
    "botol": "plastik",
    "pet": "plastik",
    # Kertas
    "kertas": "kertas",
    "paper": "kertas",
    "cardboard": "kertas",
    "kardus": "kertas",
    "newspaper": "kertas",
    # Kaca
    "kaca": "kaca",
    "glass": "kaca",
    "jar": "kaca",
    "toples": "kaca",
    # Logam
    "logam": "logam",
    "metal": "logam",
    "aluminium": "logam",
    "aluminum": "logam",
    "can": "logam",
    "kaleng": "logam",
    "tin": "logam",
    # B3 / berbahaya
    "b3": "b3",
    "hazardous": "b3",
    "hazard": "b3",
    "battery": "b3",
    "baterai": "b3",
    "chemical": "b3",
    "ewaste": "b3",
    "e_waste": "b3",
    # Catatan: frontend belum punya kategori "residu". Sampah residu
    # sementara dipetakan ke B3 agar tidak tampil sebagai label tak dikenal.
    "residual": "b3",
    "residu": "b3",
    # Validasi: bukan sampah (orang, hewan, benda utuh).
    "bukan_sampah": NON_WASTE_LABEL,
    "bukan sampah": NON_WASTE_LABEL,
    "non_waste": NON_WASTE_LABEL,
    "nonwaste": NON_WASTE_LABEL,
    "not_waste": NON_WASTE_LABEL,
    "no_waste": NON_WASTE_LABEL,
    "negative": NON_WASTE_LABEL,
    "negatif": NON_WASTE_LABEL,
    "bukan": NON_WASTE_LABEL,
}

# Peta balik: kode DB -> id frontend.
CODE_TO_LABEL = {meta.code: meta.label for meta in CATEGORIES.values()}


def normalize_label(value) -> str | None:
    """Ubah label apa pun (Inggris/Indonesia/kode DB) menjadi id frontend."""
    if value is None:
        return None

    key = (
        str(value)
        .strip()
        .lower()
        .replace("-", "_")
        .replace(" ", "_")
    )
    if not key:
        return None
    if key in ALIASES:
        return ALIASES[key]

    upper = key.upper()
    if upper in CODE_TO_LABEL:
        return CODE_TO_LABEL[upper]
    return None


def code_for_label(label: str | None) -> str | None:
    """id frontend -> kode kategori database."""
    meta = CATEGORIES.get(label or "")
    return meta.code if meta else None


def is_waste_label(label: str | None) -> bool:
    """False untuk kelas validasi 'bukan sampah' / label tak dikenal."""
    return label in CATEGORIES


def label_for_code(code: str | None) -> str | None:
    """kode kategori database -> id frontend."""
    if code is None:
        return None
    return CODE_TO_LABEL.get(str(code).upper())


def get_category(label: str | None) -> CategoryMeta | None:
    return CATEGORIES.get(label or "")


def category_payload(label: str | None) -> dict | None:
    """Bentuk kategori untuk respons JSON."""
    meta = get_category(label)
    if meta is None:
        return None
    return {
        "label": meta.label,
        "code": meta.code,
        "name": meta.name,
        "bin_color": meta.bin_color,
        "bin_type": meta.bin_type,
        "examples": meta.examples,
        "how_to_sort": meta.how_to_sort,
        "fun_fact": meta.fun_fact,
        "color_hex": meta.color_hex,
    }
