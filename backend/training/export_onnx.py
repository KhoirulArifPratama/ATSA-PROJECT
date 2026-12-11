"""Ekspor checkpoint PyTorch ke ONNX + metadata untuk backend.

Jalankan dari folder backend setelah training:
    python training/export_onnx.py

Output:
    model/waste_classifier.onnx       (model final, dipakai backend)
    model/waste_classifier.json       (metadata & metrik)
    model/metrics.json                (laporan evaluasi model final)
    model/metrics_fp32.json           (laporan model fp32, pembanding)
    model/waste_classifier_fp32.onnx  (tidak di-commit, arsip lokal)

Kuantisasi statis int8 diuji dulu akurasinya. Model int8 hanya dipakai bila
selisih akurasinya <= 1 poin persen dari fp32; jika tidak, model fp32 yang
dipakai agar akurasi tidak dikorbankan.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

# Konsol Windows (cp1252) tidak bisa mencetak emoji dari torch.onnx.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
import onnxruntime as ort
import torch
from onnxruntime.quantization import (
    CalibrationDataReader,
    QuantFormat,
    QuantType,
    quantize_static,
)
from sklearn.metrics import classification_report, confusion_matrix
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parent))
from constants import CLASSES, IMAGENET_MEAN, IMAGENET_STD, NON_WASTE_CLASS  # noqa: E402


def build_model(num_classes: int, arch: str = "mobilenet_v3_small") -> nn.Module:
    if arch == "mobilenet_v3_large":
        model = models.mobilenet_v3_large(weights=None)
    else:
        model = models.mobilenet_v3_small(weights=None)
    in_features = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features, num_classes)
    return model


def eval_transform(image_size: int):
    # Sama dengan preprocessing backend: resize sisi terpendek, center crop.
    return transforms.Compose(
        [
            transforms.Resize(int(image_size * 256 / 224)),
            transforms.CenterCrop(image_size),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )


def evaluate_onnx(
    model_path: Path,
    data_dir: Path,
    image_size: int,
    batch_size: int,
) -> dict:
    session = ort.InferenceSession(
        str(model_path), providers=["CPUExecutionProvider"]
    )
    input_name = session.get_inputs()[0].name

    test_set = datasets.ImageFolder(
        data_dir / "test", transform=eval_transform(image_size)
    )
    loader = DataLoader(test_set, batch_size=1, shuffle=False, num_workers=0)

    y_true: list[int] = []
    y_pred: list[int] = []
    started = time.time()

    for images, labels in tqdm(loader, desc=f"evaluasi {model_path.name}", leave=False):
        logits = session.run(None, {input_name: images.numpy()})[0]
        y_pred.extend(np.argmax(logits, axis=1).tolist())
        y_true.extend(labels.tolist())

    accuracy = float(np.mean(np.array(y_true) == np.array(y_pred)))
    report = classification_report(
        y_true,
        y_pred,
        target_names=list(CLASSES),
        digits=4,
        zero_division=0,
        output_dict=True,
    )
    matrix = confusion_matrix(y_true, y_pred).tolist()

    return {
        "accuracy": round(accuracy, 4),
        "classes": list(CLASSES),
        "classification_report": report,
        "confusion_matrix": matrix,
        "test_size": len(test_set),
        "elapsed_seconds": round(time.time() - started, 1),
    }


class ImageCalibrationReader(CalibrationDataReader):
    """Beri contoh input nyata untuk kalibrasi kuantisasi statis."""

    def __init__(self, data_dir: Path, image_size: int, limit: int, batch_size: int):
        self._input_name = "input"
        self._batch_size = 1
        dataset = datasets.ImageFolder(
            data_dir / "test", transform=eval_transform(image_size)
        )
        count = min(limit, len(dataset))
        subset = torch.utils.data.Subset(dataset, list(range(count)))
        self._loader = DataLoader(subset, batch_size=1, shuffle=False)
        self._iterator = iter(self._loader)
        self._done = False

    def get_next(self):
        try:
            images, _ = next(self._iterator)
        except StopIteration:
            return None
        return {self._input_name: images.numpy()}

    def rewind(self):
        self._iterator = iter(self._loader)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="training/checkpoints/best.pt")
    parser.add_argument("--metrics", default="training/checkpoints/metrics.json")
    parser.add_argument("--data", default="training/data")
    parser.add_argument("--out", default="model")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--calib-images", type=int, default=160)
    parser.add_argument(
        "--quantize",
        choices=("auto", "int8", "fp32"),
        default="auto",
        help="auto: pakai int8 hanya bila akurasinya tetap baik.",
    )
    args = parser.parse_args()

    checkpoint_path = Path(args.checkpoint).resolve()
    metrics_path = Path(args.metrics).resolve()
    data_dir = Path(args.data).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    classes = tuple(checkpoint.get("classes") or CLASSES)
    if classes != CLASSES:
        raise SystemExit(f"Urutan kelas checkpoint tidak sesuai: {classes}")

    image_size = int(checkpoint.get("image_size", 224))
    arch = str(checkpoint.get("arch", "mobilenet_v3_small"))
    model = build_model(len(classes), arch)
    model.load_state_dict(checkpoint["model_state"])
    model.eval()

    final_path = out_dir / "waste_classifier.onnx"
    fp32_path = out_dir / "waste_classifier_fp32.onnx"
    int8_path = out_dir / "waste_classifier_int8.onnx"

    dummy = torch.randn(1, 3, image_size, image_size)
    print(f"Ekspor ONNX fp32 ({arch}, {image_size}px) ...")
    torch.onnx.export(
        model,
        dummy,
        str(fp32_path),
        input_names=["input"],
        output_names=["logits"],
        # Batch dikunci 1: backend selalu mengirim satu gambar per request.
        opset_version=18,
        # Simpan bobot di dalam satu berkas .onnx agar mudah di-commit/deploy.
        external_data=False,
        do_constant_folding=True,
    )

    print("Evaluasi model fp32 ...")
    fp32_metrics = evaluate_onnx(fp32_path, data_dir, image_size, args.batch_size)
    print(f"Akurasi fp32: {fp32_metrics['accuracy']:.4f}")

    chosen = "fp32"
    final_metrics = fp32_metrics
    quantization = "fp32"

    if args.quantize in ("auto", "int8"):
        print("Kuantisasi statis int8 ...")
        try:
            quantize_static(
                str(fp32_path),
                str(int8_path),
                ImageCalibrationReader(
                    data_dir, image_size, args.calib_images, args.batch_size
                ),
                quant_format=QuantFormat.QDQ,
                per_channel=True,
                weight_type=QuantType.QInt8,
                activation_type=QuantType.QUInt8,
            )
            print("Evaluasi model int8 ...")
            int8_metrics = evaluate_onnx(
                int8_path, data_dir, image_size, args.batch_size
            )
            print(f"Akurasi int8: {int8_metrics['accuracy']:.4f}")

            drop = fp32_metrics["accuracy"] - int8_metrics["accuracy"]
            if args.quantize == "int8" or drop <= 0.01:
                chosen = "int8"
                final_metrics = int8_metrics
                quantization = "static-int8"
            else:
                print(
                    f"Int8 turun {drop * 100:.1f} poin persen; memakai model fp32."
                )
        except Exception as exc:  # noqa: BLE001 - tetap pakai fp32
            print(f"Kuantisasi gagal ({exc}); memakai model fp32.")

    shutil.copyfile(int8_path if chosen == "int8" else fp32_path, final_path)
    int8_metrics = None
    if chosen == "int8":
        int8_metrics = final_metrics

    training_metrics = {}
    if metrics_path.exists():
        training_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))

    metadata = {
        "name": "atsa-mobilenetv3-waste",
        "version": "2.2.0",
        "framework": "onnxruntime",
        "arch": arch,
        "quantization": quantization,
        "non_waste_class": NON_WASTE_CLASS,
        "description": (
            "MobileNetV3 hasil transfer learning pada dataset sampah "
            "gabungan (6 kategori + validasi bukan sampah), termasuk foto "
            "sampah dunia nyata/berantakan dan contoh orang, hewan, serta "
            "benda bukan sampah."
        ),
        "input_size": image_size,
        "resize_size": int(image_size * 256 / 224),
        "mean": list(IMAGENET_MEAN),
        "std": list(IMAGENET_STD),
        "classes": list(classes),
        "dataset": (
            "NeoAivara/Waste_Classification_data + "
            "RandyHuynh5815/TACO-Waste-Recognition + "
            "clip-benchmark/wds_voc2007 + HengJi/human_faces + "
            "edwinpalegre/trashnet_enhanced + "
            "shahzaibvohra/realwaste (Hugging Face)"
        ),
        "license_note": (
            "Dilatih untuk keperluan akademik. Dataset berasal dari "
            "Garbage Classification Dataset, TACO, Pascal VOC, TrashNet, "
            "RealWaste (CC-BY-4.0), dan data wajah publik; cek lisensi "
            "sumber sebelum penggunaan komersial."
        ),
        "created_at": time.strftime("%Y-%m-%d"),
        "training": {
            "best_epoch": training_metrics.get("best_epoch"),
            "best_val_accuracy": training_metrics.get("best_val_accuracy"),
            "history": training_metrics.get("history", []),
        },
        "metrics": final_metrics,
        "metrics_fp32": fp32_metrics,
    }
    if int8_metrics is not None:
        metadata["metrics_int8"] = int8_metrics

    (out_dir / "waste_classifier.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out_dir / "metrics.json").write_text(
        json.dumps(final_metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out_dir / "metrics_fp32.json").write_text(
        json.dumps(fp32_metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    size_mb = final_path.stat().st_size / (1024 * 1024)
    print(f"\nModel final: {final_path} ({size_mb:.2f} MB, {quantization})")
    print(f"Akurasi final: {final_metrics['accuracy']:.4f}")
    print(f"Metadata: {out_dir / 'waste_classifier.json'}")


if __name__ == "__main__":
    main()
