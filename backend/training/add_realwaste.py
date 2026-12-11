"""Tambah foto sampah dunia nyata (RealWaste) ke dataset latih/val/uji.

RealWaste berisi foto sampah asli yang diambil di lingkungan TPA/landfill
(bukan foto studio seperti Garbage Classification/TrashNet). Ini membantu
model mengenali sampah yang berserakan, bercampur, dan berlatar ramai —
persis kondisi foto di tong sampah.

Sumber : https://huggingface.co/datasets/shahzaibvohra/realwaste
Lisensi: CC-BY-4.0

Dari folder backend:
    python training/add_realwaste.py
    python training/add_realwaste.py --data training/data --size 256
"""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from PIL import Image

REPO_ID = "shahzaibvohra/realwaste"

# Kelas RealWaste -> kelas aplikasi. "Miscellaneous Trash" dan
# "Textile Trash" sengaja dilewati karena tidak ada padanannya.
CLASS_MAP = {
    "Plastic": "plastik",
    "Metal": "logam",
    "Paper": "kertas",
    "Cardboard": "kertas",
    "Glass": "kaca",
    "Vegetation": "organik",
    "Food Organics": "organik",
}

SPLITS = ("train", "val", "test")
RATIOS = {"train": 0.8, "val": 0.1, "test": 0.1}


def to_square(image: Image.Image, size: int) -> Image.Image:
    width, height = image.size
    scale = max(size / width, size / height)
    new_size = (max(1, round(width * scale)), max(1, round(height * scale)))
    if new_size != (width, height):
        image = image.resize(new_size, Image.Resampling.BICUBIC)
    width, height = image.size
    left = max(0, (width - size) // 2)
    top = max(0, (height - size) // 2)
    return image.crop((left, top, left + size, top + size))


def class_of(file_name: str) -> str | None:
    for source_name in CLASS_MAP:
        if file_name.startswith(f"{source_name}_"):
            return CLASS_MAP[source_name]
    return None


def download(cache_dir: Path):
    from huggingface_hub import snapshot_download

    patterns = [f"{name}_*.jpg" for name in CLASS_MAP]
    return Path(
        snapshot_download(
            repo_id=REPO_ID,
            repo_type="dataset",
            cache_dir=str(cache_dir),
            allow_patterns=patterns,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="training/data")
    parser.add_argument("--cache", default="training/cache/realwaste")
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    data_dir = Path(args.data).resolve()
    cache_dir = Path(args.cache).resolve()
    rng = random.Random(args.seed)

    for split in SPLITS:
        if not (data_dir / split).is_dir():
            raise SystemExit(f"Folder tidak ditemukan: {data_dir / split}")

    print(f"Mengunduh RealWaste ({REPO_ID}) ...")
    snapshot = download(cache_dir)
    files = [p for p in snapshot.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
    print(f"Gambar terunduh: {len(files)}")

    by_class: dict[str, list[Path]] = defaultdict(list)
    for path in files:
        mapped = class_of(path.name)
        if mapped:
            by_class[mapped].append(path)

    summary: dict[str, dict] = {}
    added = 0
    for label, items in sorted(by_class.items()):
        items = sorted(items)
        rng.shuffle(items)

        count = len(items)
        n_val = max(1, round(count * RATIOS["val"]))
        n_test = max(1, round(count * RATIOS["test"]))
        n_train = count - n_val - n_test
        chunks = {
            "train": items[:n_train],
            "val": items[n_train : n_train + n_val],
            "test": items[n_train + n_val :],
        }

        summary[label] = {}
        for split, chunk in chunks.items():
            target_dir = data_dir / split / label
            target_dir.mkdir(parents=True, exist_ok=True)
            for index, source in enumerate(chunk):
                target = target_dir / f"rw_{source.stem.lower().replace(' ', '-')}.jpg"
                if target.exists():
                    continue
                with Image.open(source) as probe:
                    image = probe.convert("RGB")
                to_square(image, args.size).save(
                    target, "JPEG", quality=88, optimize=True
                )
                added += 1
            summary[label][split] = len(chunk)

        print(
            f"  {label:8s} train={summary[label]['train']:4d} "
            f"val={summary[label]['val']:3d} test={summary[label]['test']:3d}"
        )

    manifest_path = data_dir / "sources_realwaste.json"
    manifest_path.write_text(
        json.dumps(
            {
                "dataset": REPO_ID,
                "license": "CC-BY-4.0",
                "note": "Foto sampah asli di lingkungan TPA (landfill).",
                "class_map": CLASS_MAP,
                "summary": summary,
                "added": added,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    total = sum(summary[c][s] for c in summary for s in SPLITS)
    print(f"\nDitambahkan {added} berkas baru (total RealWaste di dataset: {total}).")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
