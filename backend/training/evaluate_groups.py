"""Laporan akurasi model per kelompok foto (close-up vs berserakan).

Kelompok ditentukan dari nama berkas:
  - rw_*            : RealWaste (foto asli di TPA)
  - taco_scene_*    : TACO scene (banyak objek berserakan)
  - taco_<id>_<id>  : TACO crop (satu objek di lingkungan nyata)
  - lainnya         : dataset close-up (studio)

Dari folder backend:
    python training/evaluate_groups.py
    python training/evaluate_groups.py --data training/data/test
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.services import classifier  # noqa: E402


def group_of(name: str) -> str:
    if name.startswith("rw_"):
        return "RealWaste (dunia nyata)"
    if re.match(r"taco_scene_\d+", name):
        return "TACO scene (berserakan)"
    if re.match(r"taco_\d+_\d+", name):
        return "TACO crop (satu objek)"
    return "Close-up (studio)"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="training/data/test")
    args = parser.parse_args()

    test_dir = Path(args.data).resolve()
    files = sorted(
        p
        for p in test_dir.rglob("*")
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    )
    if not files:
        raise SystemExit(f"Tidak ada gambar di {test_dir}")

    print(f"Model: {classifier.MODEL_NAME} | TTA: {classifier.USE_TTA}")
    print(f"Total gambar: {len(files)}\n")

    groups = defaultdict(lambda: {"n": 0, "ok": 0, "conf": 0.0})
    per_class = defaultdict(lambda: {"n": 0, "ok": 0})
    correct_total = 0

    for index, path in enumerate(files, 1):
        truth = path.parent.name
        prediction = classifier.predict(path.read_bytes())

        bucket = groups[group_of(path.name)]
        bucket["n"] += 1
        bucket["conf"] += prediction.confidence
        per_class[truth]["n"] += 1
        if prediction.label == truth:
            bucket["ok"] += 1
            per_class[truth]["ok"] += 1
            correct_total += 1

        if index % 250 == 0:
            print(f"  ... {index}/{len(files)}", flush=True)

    print("\n=== PER KELOMPOK ===")
    for name, data in sorted(groups.items(), key=lambda kv: -kv[1]["n"]):
        acc = data["ok"] / data["n"] * 100
        print(
            f"{name:<28} n={data['n']:>4}  akurasi={acc:6.2f}%"
            f"  conf={data['conf']/data['n']:.3f}"
        )

    print("\n=== PER KELAS ===")
    for name, data in sorted(per_class.items()):
        acc = data["ok"] / data["n"] * 100
        print(f"{name:<14} n={data['n']:>4}  akurasi={acc:6.2f}%")

    print(f"\nAKURASI TOTAL: {correct_total/len(files)*100:.2f}% ({len(files)} gambar)")


if __name__ == "__main__":
    main()
