"""Siapkan dataset latih dari Hugging Face menjadi folder ImageFolder.

Sumber: NeoAivara/Waste_Classification_data (12 kelas, 15.515 gambar).
Hanya kelas yang dipakai aplikasi yang disimpan, lalu dipetakan ke 6 label:
organik, plastik, kertas, kaca, logam, b3.

Jalankan dari folder backend:
    python training/prepare_dataset.py
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from datasets import load_dataset
from PIL import Image
from tqdm import tqdm

CLASSES = ("organik", "plastik", "kertas", "kaca", "logam", "b3")

# Label dataset -> label aplikasi. Kelas clothes/shoes/trash sengaja
# dibuang karena tidak ada padanannya di UI ATSA.
LABEL_MAP = {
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


def center_square(image: Image.Image, size: int) -> Image.Image:
    """Potong tengah menjadi persegi lalu resize (menjaga rasio)."""
    image = image.convert("RGB")
    width, height = image.size
    side = min(width, height)
    left = (width - side) // 2
    top = (height - side) // 2
    image = image.crop((left, top, left + side, top + side))
    return image.resize((size, size), Image.Resampling.BICUBIC)


def split_counts(total: int) -> tuple[int, int, int]:
    """80/10/10 dengan sisa masuk ke train."""
    val = max(1, int(total * 0.1))
    test = max(1, int(total * 0.1))
    train = total - val - test
    return train, val, test


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="NeoAivara/Waste_Classification_data")
    parser.add_argument("--split", default="train")
    parser.add_argument("--out", default="training/data")
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    if out_dir.exists():
        raise SystemExit(
            f"{out_dir} sudah ada. Hapus dulu bila ingin menyiapkan ulang."
        )

    print(f"Memuat dataset {args.dataset} ...")
    dataset = load_dataset(args.dataset, split=args.split)
    names = dataset.features["label"].names
    print("Label sumber:", names)
    print("Jumlah gambar:", len(dataset))

    per_class: dict[str, list[int]] = defaultdict(list)
    skipped = Counter()

    for index, label_id in enumerate(tqdm(dataset["label"], desc="Membaca label")):
        source_label = names[label_id]
        target = LABEL_MAP.get(source_label)
        if target is None:
            skipped[source_label] += 1
            continue
        per_class[target].append(index)

    print("Dibuang (tidak dipakai):", dict(skipped))

    rng = random.Random(args.seed)
    summary = {"source": args.dataset, "classes": list(CLASSES), "splits": {}}

    for class_name in CLASSES:
        indexes = per_class[class_name]
        rng.shuffle(indexes)
        train_n, val_n, test_n = split_counts(len(indexes))
        subsets = {
            "train": indexes[:train_n],
            "val": indexes[train_n : train_n + val_n],
            "test": indexes[train_n + val_n :],
        }
        summary["splits"][class_name] = {
            split: len(items) for split, items in subsets.items()
        }
        print(f"{class_name}: {len(indexes)} gambar -> {summary['splits'][class_name]}")

        for split, items in subsets.items():
            target_dir = out_dir / split / class_name
            target_dir.mkdir(parents=True, exist_ok=True)

            for index in tqdm(items, desc=f"{split}/{class_name}", leave=False):
                try:
                    image = dataset[index]["image"]
                    image = center_square(image, args.size)
                    image.save(
                        target_dir / f"{index:06d}.jpg",
                        format="JPEG",
                        quality=90,
                        optimize=True,
                    )
                except Exception as exc:  # noqa: BLE001
                    print(f"Lewati index {index}: {exc}")

    summary["total"] = sum(
        values
        for per_split in summary["splits"].values()
        for values in per_split.values()
    )
    (out_dir / "metadata.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("\nSelesai. Ringkasan:")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
