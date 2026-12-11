"""Latih MobileNetV3 untuk klasifikasi 6 kategori sampah + validasi
"bukan sampah" ATSA.

Jalankan dari folder backend (setelah prepare_dataset.py):
    python training/train.py --epochs 10 --batch-size 32

Output:
    training/checkpoints/best.pt
    training/checkpoints/metrics.json
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import classification_report, confusion_matrix
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parent))
from constants import CLASSES, IMAGENET_MEAN, IMAGENET_STD, NON_WASTE_CLASS  # noqa: E402



def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(False)


def build_transforms(image_size: int):
    train_tf = transforms.Compose(
        [
            # Skala lebih lebar: objek bisa kecil di foto tong/lingkungan.
            transforms.RandomResizedCrop(
                image_size, scale=(0.5, 1.0), ratio=(0.75, 1.33)
            ),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(12),
            transforms.RandomPerspective(distortion_scale=0.15, p=0.2),
            transforms.ColorJitter(
                brightness=0.25, contrast=0.25, saturation=0.25, hue=0.06
            ),
            transforms.RandomApply(
                [transforms.GaussianBlur(kernel_size=3)], p=0.1
            ),
            transforms.RandomGrayscale(p=0.05),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )
    eval_tf = transforms.Compose(
        [
            transforms.Resize(int(image_size * 256 / 224)),
            transforms.CenterCrop(image_size),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )
    return train_tf, eval_tf


def build_model(num_classes: int, arch: str = "mobilenet_v3_small") -> nn.Module:
    if arch == "mobilenet_v3_large":
        weights = models.MobileNet_V3_Large_Weights.IMAGENET1K_V2
        model = models.mobilenet_v3_large(weights=weights)
    else:
        weights = models.MobileNet_V3_Small_Weights.IMAGENET1K_V1
        model = models.mobilenet_v3_small(weights=weights)
    in_features = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features, num_classes)
    return model


def class_weights(targets: list[int], num_classes: int) -> torch.Tensor:
    counts = np.bincount(targets, minlength=num_classes).astype(np.float64)
    counts[counts == 0] = 1
    weights = (1.0 / counts) ** 0.5
    weights = weights / weights.mean()
    weights = np.clip(weights, 0.5, 2.5)
    return torch.tensor(weights, dtype=torch.float32)


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    optimizer: torch.optim.Optimizer | None = None,
) -> tuple[float, float]:
    training = optimizer is not None
    model.train(training)

    total_loss = 0.0
    correct = 0
    total = 0
    description = "latih" if training else "validasi"

    context = torch.enable_grad() if training else torch.no_grad()
    with context:
        for images, labels in tqdm(loader, desc=description, leave=False):
            images = images.to(device)
            labels = labels.to(device)

            if training:
                optimizer.zero_grad(set_to_none=True)

            logits = model(images)
            loss = criterion(logits, labels)

            if training:
                loss.backward()
                optimizer.step()

            total_loss += float(loss.item()) * labels.size(0)
            predictions = logits.argmax(dim=1)
            correct += int((predictions == labels).sum().item())
            total += labels.size(0)

    return total_loss / max(1, total), correct / max(1, total)


@torch.no_grad()
def evaluate(
    model: nn.Module, loader: DataLoader, device: torch.device
) -> tuple[list[int], list[int]]:
    model.eval()
    y_true: list[int] = []
    y_pred: list[int] = []

    for images, labels in tqdm(loader, desc="uji", leave=False):
        images = images.to(device)
        logits = model(images)
        y_pred.extend(logits.argmax(dim=1).cpu().tolist())
        y_true.extend(labels.tolist())

    return y_true, y_pred


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="training/data")
    parser.add_argument("--out", default="training/checkpoints")
    parser.add_argument("--arch", default="mobilenet_v3_small")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--image-size", type=int, default=160)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--label-smoothing", type=float, default=0.1)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--resume",
        default="",
        help="Lanjutkan/fine-tune dari checkpoint .pt (mis. training/checkpoints/best.pt)",
    )
    args = parser.parse_args()

    set_seed(args.seed)
    torch.set_num_threads(args.threads)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device} | threads: {args.threads}")

    data_dir = Path(args.data).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    train_tf, eval_tf = build_transforms(args.image_size)
    train_set = datasets.ImageFolder(data_dir / "train", transform=train_tf)
    val_set = datasets.ImageFolder(data_dir / "val", transform=eval_tf)
    test_set = datasets.ImageFolder(data_dir / "test", transform=eval_tf)

    if train_set.classes != list(CLASSES):
        raise SystemExit(f"Urutan kelas tidak sesuai: {train_set.classes}")

    print("Jumlah data:", len(train_set), len(val_set), len(test_set))
    print("Kelas:", train_set.classes)
    for index, class_name in enumerate(train_set.classes):
        counts = [0, 0, 0]
        for dataset_index, split_set in enumerate((train_set, val_set, test_set)):
            counts[dataset_index] = sum(
                1 for target in split_set.targets if target == index
            )
        print(
            f"  {class_name:14s} train={counts[0]:5d} "
            f"val={counts[1]:4d} test={counts[2]:4d}"
        )

    loader_args = {
        "batch_size": args.batch_size,
        "num_workers": args.workers,
        "pin_memory": False,
    }
    train_loader = DataLoader(train_set, shuffle=True, **loader_args)
    val_loader = DataLoader(val_set, shuffle=False, **loader_args)
    test_loader = DataLoader(test_set, shuffle=False, **loader_args)

    model = build_model(len(CLASSES), args.arch).to(device)
    if args.resume:
        resume_path = Path(args.resume).resolve()
        if not resume_path.exists():
            raise SystemExit(f"Checkpoint tidak ditemukan: {resume_path}")
        checkpoint = torch.load(resume_path, map_location=device)
        model.load_state_dict(checkpoint["model_state"])
        print(
            f"Melanjutkan dari {resume_path.name} "
            f"(epoch {checkpoint.get('epoch')}, "
            f"val_acc {checkpoint.get('val_accuracy')})"
        )
    weights = class_weights(train_set.targets, len(CLASSES)).to(device)
    print("Bobot kelas:", weights.tolist())

    criterion = nn.CrossEntropyLoss(
        weight=weights, label_smoothing=args.label_smoothing
    )
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=args.lr, weight_decay=args.weight_decay
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=args.epochs
    )

    best_accuracy = 0.0
    best_epoch = 0
    history: list[dict] = []
    started = time.time()

    for epoch in range(1, args.epochs + 1):
        print(f"\n===== Epoch {epoch}/{args.epochs} =====")
        train_loss, train_acc = run_epoch(
            model, train_loader, criterion, device, optimizer
        )
        val_loss, val_acc = run_epoch(model, val_loader, criterion, device)
        scheduler.step()

        record = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "train_accuracy": round(train_acc, 4),
            "val_loss": round(val_loss, 4),
            "val_accuracy": round(val_acc, 4),
            "lr": scheduler.get_last_lr()[0],
            "elapsed_seconds": round(time.time() - started, 1),
        }
        history.append(record)
        print(json.dumps(record, ensure_ascii=False))

        if val_acc > best_accuracy:
            best_accuracy = val_acc
            best_epoch = epoch
            torch.save(
                {
                    "model_state": model.state_dict(),
                    "classes": list(CLASSES),
                    "non_waste_class": NON_WASTE_CLASS,
                    "arch": args.arch,
                    "image_size": args.image_size,
                    "mean": IMAGENET_MEAN,
                    "std": IMAGENET_STD,
                    "epoch": epoch,
                    "val_accuracy": val_acc,
                },
                out_dir / "best.pt",
            )
            print(f"  -> checkpoint baru (val_acc={val_acc:.4f})")

        if epoch - best_epoch >= args.patience:
            print("Berhenti lebih awal: tidak ada peningkatan.")
            break

    checkpoint = torch.load(out_dir / "best.pt", map_location=device)
    model.load_state_dict(checkpoint["model_state"])
    print(f"\nEvaluasi model terbaik (epoch {checkpoint['epoch']}) ...")

    y_true, y_pred = evaluate(model, test_loader, device)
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

    metrics = {
        "accuracy": round(accuracy, 4),
        "best_epoch": checkpoint["epoch"],
        "best_val_accuracy": round(float(checkpoint["val_accuracy"]), 4),
        "classes": list(CLASSES),
        "non_waste_class": NON_WASTE_CLASS,
        "classification_report": report,
        "confusion_matrix": matrix,
        "history": history,
        "train_size": len(train_set),
        "val_size": len(val_set),
        "test_size": len(test_set),
        "elapsed_seconds": round(time.time() - started, 1),
    }
    (out_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"\nAkurasi test: {accuracy:.4f}")
    print(classification_report(y_true, y_pred, target_names=list(CLASSES), digits=4))
    print("Confusion matrix:")
    print(np.array(matrix))
    print(f"Metrik disimpan: {out_dir / 'metrics.json'}")


if __name__ == "__main__":
    main()
