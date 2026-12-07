"""Verifikasi cepat model lewat jalur yang sama dengan API.

Menjalankan `app.services.classifier.predict` pada beberapa gambar test
per kelas, sehingga preprocessing + ONNX + metadata ikut teruji.

Dari folder backend:
    python training/verify_model.py --per-class 5
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services import classifier  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="training/data/test")
    parser.add_argument("--per-class", type=int, default=5)
    args = parser.parse_args()

    print(
        "Model:",
        classifier.MODEL_NAME,
        "| framework:",
        classifier.MODEL_FRAMEWORK,
        "| siap:",
        classifier.model_available(),
    )

    test_dir = Path(args.data).resolve()
    total = 0
    correct = 0

    for class_dir in sorted(p for p in test_dir.iterdir() if p.is_dir()):
        expected = class_dir.name
        images = sorted(class_dir.glob("*.jpg"))[: args.per_class]
        hits = 0
        for image_path in images:
            prediction = classifier.predict(
                image_path.read_bytes(), image_path.name
            )
            ok = prediction.label == expected
            hits += int(ok)
            total += 1
            correct += int(ok)
            mark = "OK " if ok else "SALAH"
            print(
                f"{mark} {expected:8s} -> {prediction.label:8s} "
                f"({prediction.confidence:.3f}) {image_path.name}"
            )
        print(f"  {expected}: {hits}/{len(images)}")

    print(f"\nTotal: {correct}/{total} = {correct / max(1, total):.2%}")


if __name__ == "__main__":
    main()
