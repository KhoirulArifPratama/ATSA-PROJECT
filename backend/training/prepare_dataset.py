"""Siapkan dataset latih ATSA dari beberapa sumber.

Sumber data:
1. ``base``     : NeoAivara/Waste_Classification_data (6 kategori sampah).
2. ``taco``     : RandyHuynh5815/TACO-Waste-Recognition â€” foto sampah di
                  dunia nyata (berserakan, di jalan, di tong) beserta
                  anotasi. Dipakai sebagai crop objek + foto scene utuh.
3. ``voc``      : Pascal VOC 2007 â€” orang, hewan, kendaraan, dan benda
                  sehari-hari sebagai contoh "bukan sampah".
4. ``faces``    : foto wajah manusia sebagai contoh "bukan sampah".
5. ``textile``  : contoh pakaian/sepatu dari dataset dasar (benda utuh,
                  bukan sampah) sebagai negatif tambahan.

Semua sumber digabung ke folder ImageFolder:

    training/data/{train,val,test}/{kelas}/*.jpg

Kelas: b3, bukan_sampah, kaca, kertas, logam, organik, plastik.

Skrip aman dijalankan berulang: sumber yang sudah selesai dicatat di
``training/data/sources.json`` dan dilewati. Gunakan ``--force`` untuk
membangun ulang dari nol.

Contoh (dari folder backend):

    python training/prepare_dataset.py --taco-max-images 800
    python training/prepare_dataset.py --sources taco,voc
"""

from __future__ import annotations

import argparse
import io
import json
import random
import shutil
import sys
import tarfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parent))
from constants import (  # noqa: E402
    BASE_DATASET,
    BASE_LABEL_MAP,
    BASE_NEGATIVE_LABELS,
    CLASSES,
    FACES_DATASET,
    NON_WASTE_CLASS,
    TACO_DATASET,
    TRASHNET_DATASET,
    TRASHNET_LABEL_MAP,
    VOC_DATASET,
    VOC_EXCLUDED_CLASSES,
    WASTE_CLASSES,
    map_taco_category,
)

TRAINING_DIR = Path(__file__).resolve().parent
DEFAULT_CACHE = TRAINING_DIR / "cache"
JPEG_QUALITY = 90


# ---------------------------------------------------------------------------
# Utilitas gambar & split
# ---------------------------------------------------------------------------
def to_square(image: Image.Image, size: int) -> Image.Image:
    """Perbesar/ perkecil lalu crop tengah menjadi persegi (menjaga rasio)."""
    image = image.convert("RGB")
    width, height = image.size
    if width <= 0 or height <= 0:
        raise ValueError("Ukuran gambar tidak valid")

    scale = max(size / width, size / height)
    new_size = (max(1, round(width * scale)), max(1, round(height * scale)))
    if new_size != (width, height):
        image = image.resize(new_size, Image.Resampling.BICUBIC)

    width, height = image.size
    left = max(0, (width - size) // 2)
    top = max(0, (height - size) // 2)
    return image.crop((left, top, left + size, top + size))


def split_counts(total: int) -> tuple[int, int, int]:
    """80/10/10; sisa masuk train, minimal 1 val & 1 test bila cukup."""
    if total < 3:
        return total, 0, 0
    val = max(1, int(total * 0.1))
    test = max(1, int(total * 0.1))
    train = total - val - test
    if train < 1:
        train = total
        val = 0
        test = 0
    return train, val, test


def crop_with_padding(
    image: Image.Image, bbox: list[float], pad: float = 0.15
) -> Image.Image:
    """Crop bbox anotasi dengan sedikit konteks di sekelilingnya."""
    width, height = image.size
    x, y, w, h = (float(value) for value in bbox)
    pad_x = w * pad
    pad_y = h * pad
    left = max(0, int(x - pad_x))
    top = max(0, int(y - pad_y))
    right = min(width, int(x + w + pad_x))
    bottom = min(height, int(y + h + pad_y))
    if right - left < 8 or bottom - top < 8:
        raise ValueError("Crop terlalu kecil")
    return image.crop((left, top, right, bottom))


def save_jpeg(image: Image.Image, target: Path, size: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    to_square(image, size).save(
        target, format="JPEG", quality=JPEG_QUALITY, optimize=True
    )


def prepare_out_dir(out_dir: Path, force: bool) -> dict:
    manifest_path = out_dir / "sources.json"
    if force and out_dir.exists():
        print(f"Menghapus {out_dir} (--force) ...")
        shutil.rmtree(out_dir)

    out_dir.mkdir(parents=True, exist_ok=True)
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except ValueError:
            manifest = {}
    else:
        manifest = {}
    manifest.setdefault("sources", {})
    manifest["classes"] = list(CLASSES)
    manifest["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    return manifest


def write_manifest(out_dir: Path, manifest: dict) -> None:
    counts: dict[str, dict[str, int]] = {}
    for split in ("train", "val", "test"):
        counts[split] = {}
        for class_name in CLASSES:
            folder = out_dir / split / class_name
            counts[split][class_name] = (
                len(list(folder.glob("*.jpg"))) if folder.is_dir() else 0
            )
    manifest["counts"] = counts
    manifest["total"] = sum(
        value for per_split in counts.values() for value in per_split.values()
    )
    manifest["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    (out_dir / "sources.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def ensure_class_dirs(out_dir: Path) -> None:
    """Pastikan semua split punya 7 folder kelas yang tidak kosong."""
    for split in ("train", "val", "test"):
        for class_name in CLASSES:
            (out_dir / split / class_name).mkdir(parents=True, exist_ok=True)

    # Salin satu gambar train ke split yang kosong agar ImageFolder konsisten.
    for split in ("val", "test"):
        for class_name in CLASSES:
            target_dir = out_dir / split / class_name
            if any(target_dir.glob("*.jpg")):
                continue
            source_dir = out_dir / "train" / class_name
            source = next(iter(sorted(source_dir.glob("*.jpg"))), None)
            if source is None:
                continue
            target = target_dir / f"fallback_{source.name}"
            shutil.copyfile(source, target)
            print(f"  fallback {split}/{class_name}: {target.name}")


def existing_base_ready(out_dir: Path) -> bool:
    return all(
        any((out_dir / "train" / class_name).glob("*.jpg"))
        for class_name in WASTE_CLASSES
    )


# ---------------------------------------------------------------------------
# Emit item ke split (dipakai semua sumber)
# ---------------------------------------------------------------------------
def emit_items(
    items: list[dict],
    out_dir: Path,
    rng: random.Random,
    label: str,
    save_one,
) -> dict:
    """Acak per kelas, bagi 80/10/10, lalu simpan lewat ``save_one``."""
    by_class: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        by_class[item["class"]].append(item)

    summary: dict[str, dict[str, int]] = {}
    for class_name in sorted(by_class):
        group = by_class[class_name]
        rng.shuffle(group)
        train_n, val_n, _ = split_counts(len(group))
        subsets = {
            "train": group[:train_n],
            "val": group[train_n : train_n + val_n],
            "test": group[train_n + val_n :],
        }
        summary[class_name] = {key: len(value) for key, value in subsets.items()}

        for split, subset in subsets.items():
            target_dir = out_dir / split / class_name
            target_dir.mkdir(parents=True, exist_ok=True)
            for item in tqdm(
                subset, desc=f"{label} {split}/{class_name}", leave=False
            ):
                target = target_dir / f"{item['key']}.jpg"
                if target.exists():
                    continue
                try:
                    save_one(item, target)
                except Exception as exc:  # noqa: BLE001 - lewati gambar rusak
                    print(f"  lewati {item['key']}: {exc}")

    return summary


def log_summary(source: str, summary: dict) -> None:
    total = sum(
        value for per_split in summary.values() for value in per_split.values()
    )
    print(f"{source}: {total} gambar")
    for class_name, per_split in sorted(summary.items()):
        print(f"  {class_name:14s} {per_split}")


# ---------------------------------------------------------------------------
# Sumber 1: dataset dasar
# ---------------------------------------------------------------------------
def prepare_base(
    out_dir: Path,
    rng: random.Random,
    size: int,
    dataset_id: str,
    split: str,
) -> dict:
    from datasets import load_dataset

    print(f"Memuat dataset dasar {dataset_id} ...")
    dataset = load_dataset(dataset_id, split=split)
    names = dataset.features["label"].names
    print("Label sumber:", names)

    items: list[dict] = []
    skipped = Counter()
    for index, label_id in enumerate(tqdm(dataset["label"], desc="Membaca label")):
        source_label = names[label_id]
        target = BASE_LABEL_MAP.get(source_label)
        if target is None:
            skipped[source_label] += 1
            continue
        items.append(
            {
                "key": f"base_{index:06d}",
                "class": target,
                "index": index,
            }
        )

    print("Dibuang:", dict(skipped))

    def save_one(item: dict, target: Path) -> None:
        image = dataset[item["index"]]["image"]
        save_jpeg(image, target, size)

    summary = emit_items(items, out_dir, rng, "base", save_one)
    log_summary("base", summary)
    return {"dataset": dataset_id, "split": split, "summary": summary}


# ---------------------------------------------------------------------------
# Sumber 2: TACO (sampah dunia nyata / berserakan)
# ---------------------------------------------------------------------------
def download_taco_images(
    image_metas: list[dict], cache_dir: Path, max_workers: int = 8
) -> dict[str, Path]:
    """Unduh gambar TACO via URL 640px (Flickr) atau Hugging Face.

    Versi 640px jauh lebih kecil (Â±80 KB vs Â±1,2 MB) sehingga lebih cepat
    dan cukup untuk input model 160-224 px.
    """
    import urllib.parse
    import urllib.request

    image_dir = cache_dir / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    def fetch(meta: dict) -> tuple[str, Path]:
        file_name = meta["file_name"]
        image_id = meta["id"]
        target = image_dir / f"{int(image_id):05d}.jpg"
        if target.exists() and target.stat().st_size > 1024:
            return file_name, target

        url = meta.get("flickr_640_url") or meta.get("flickr_url")
        if not url or "staticflickr" not in url:
            url = (
                "https://huggingface.co/datasets/"
                f"{TACO_DATASET}/resolve/main/{urllib.parse.quote(file_name)}"
            )

        last_error: Exception | None = None
        for attempt in range(3):
            try:
                request = urllib.request.Request(
                    url, headers={"User-Agent": "ATSA-dataset/1.0 (+academic)"}
                )
                with urllib.request.urlopen(request, timeout=45) as response:
                    data = response.read()
                if len(data) < 1024:
                    raise ValueError("Berkas terlalu kecil")
                target.write_bytes(data)
                return file_name, target
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                time.sleep(1 + attempt * 2)

        raise RuntimeError(f"gagal unduh {file_name}: {last_error}")

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(fetch, meta): meta for meta in image_metas}
        for future in tqdm(
            as_completed(futures), total=len(futures), desc="unduh TACO"
        ):
            meta = futures[future]
            try:
                key, path = future.result()
                paths[key] = path
            except Exception as exc:  # noqa: BLE001
                print(f"  {exc}")
    return paths


def prepare_taco(
    out_dir: Path,
    cache_dir: Path,
    rng: random.Random,
    size: int,
    max_images: int,
    crops_per_image: int,
) -> dict:
    from huggingface_hub import hf_hub_download

    cache_dir.mkdir(parents=True, exist_ok=True)
    print(f"Mengunduh anotasi TACO {TACO_DATASET} ...")
    annotations_path = Path(
        hf_hub_download(
            repo_id=TACO_DATASET,
            filename="annotations.json",
            repo_type="dataset",
            cache_dir=str(cache_dir),
        )
    )
    data = json.loads(annotations_path.read_text(encoding="utf-8"))

    categories = {item["id"]: item for item in data.get("categories", [])}
    images = {item["id"]: item for item in data.get("images", [])}

    anns_by_image: dict[int, list[dict]] = defaultdict(list)
    for ann in data.get("annotations", []):
        category = categories.get(ann.get("category_id"))
        if category is None:
            continue
        mapped = map_taco_category(
            category.get("name", ""), category.get("supercategory", "")
        )
        if mapped is None:
            continue
        bbox = ann.get("bbox") or []
        if len(bbox) != 4:
            continue
        bbox_w, bbox_h = float(bbox[2]), float(bbox[3])
        image = images.get(ann.get("image_id"))
        if image is None:
            continue
        image_area = max(1.0, float(image.get("width", 1)) * float(image.get("height", 1)))
        if bbox_w < 32 or bbox_h < 32:
            continue
        if (bbox_w * bbox_h) / image_area < 0.004:
            continue
        anns_by_image[ann["image_id"]].append(
            {"bbox": bbox, "class": mapped, "id": ann.get("id")}
        )

    usable_ids = sorted(anns_by_image)
    print(f"Gambar TACO dengan objek terpetakan: {len(usable_ids)}")
    if max_images and len(usable_ids) > max_images:
        usable_ids = rng.sample(usable_ids, max_images)

    items: list[dict] = []
    for image_id in usable_ids:
        image_info = images[image_id]
        file_name = image_info["file_name"]
        anns = anns_by_image[image_id]

        # Foto scene utuh: label = kelas dengan total luas bbox terbesar.
        area_by_class: dict[str, float] = defaultdict(float)
        for ann in anns:
            area_by_class[ann["class"]] += float(ann["bbox"][2]) * float(ann["bbox"][3])
        dominant = max(area_by_class, key=area_by_class.get)
        items.append(
            {
                "key": f"taco_scene_{image_id:05d}",
                "class": dominant,
                "file_name": file_name,
                "bbox": None,
                "image_id": image_id,
            }
        )

        # Crop tiap objek (maksimal crops_per_image, pilih yang terbesar).
        anns_sorted = sorted(
            anns, key=lambda a: float(a["bbox"][2]) * float(a["bbox"][3]), reverse=True
        )
        for ann in anns_sorted[:crops_per_image]:
            items.append(
                {
                    "key": f"taco_{image_id:05d}_{ann['id']}",
                    "class": ann["class"],
                    "file_name": file_name,
                    "bbox": ann["bbox"],
                    "image_id": image_id,
                }
            )

    needed_files = sorted({item["file_name"] for item in items})
    file_to_meta = {meta["file_name"]: meta for meta in images.values()}
    image_metas = [file_to_meta[name] for name in needed_files if name in file_to_meta]
    print(f"Mengunduh {len(image_metas)} gambar TACO ...")
    local_paths = download_taco_images(image_metas, cache_dir)

    def save_one(item: dict, target: Path) -> None:
        path = local_paths.get(item["file_name"])
        if path is None:
            raise FileNotFoundError(item["file_name"])
        with Image.open(path) as probe:
            image = probe.convert("RGB")
        if item["bbox"] is not None:
            image = crop_with_padding(image, item["bbox"])
        save_jpeg(image, target, size)

    summary = emit_items(items, out_dir, rng, "taco", save_one)
    log_summary("taco", summary)
    return {
        "dataset": TACO_DATASET,
        "images_used": len(usable_ids),
        "summary": summary,
    }


# ---------------------------------------------------------------------------
# Sumber 3: Pascal VOC (negatif: orang, hewan, benda)
# ---------------------------------------------------------------------------
def download_file(repo_id: str, filename: str, cache_dir: Path) -> Path:
    from huggingface_hub import hf_hub_download

    return Path(
        hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            repo_type="dataset",
            cache_dir=str(cache_dir),
        )
    )


def prepare_voc(
    out_dir: Path,
    cache_dir: Path,
    rng: random.Random,
    size: int,
    limit: int,
    max_shards: int = 4,
) -> dict:
    cache_dir.mkdir(parents=True, exist_ok=True)
    print(f"Menyiapkan negatif Pascal VOC ({VOC_DATASET}) ...")

    classnames_path = download_file(VOC_DATASET, "classnames.txt", cache_dir)
    classnames = [
        line.strip()
        for line in classnames_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    # Cari daftar shard train.
    try:
        shard_count = int(
            download_file(VOC_DATASET, "train/nshards.txt", cache_dir)
            .read_text(encoding="utf-8")
            .strip()
        )
    except Exception:  # noqa: BLE001
        shard_count = 4
    shard_count = max(1, min(shard_count, max_shards))
    shard_names = [f"train/{index}.tar" for index in range(shard_count)]

    descriptors: list[dict] = []
    for shard_name in shard_names:
        try:
            shard_path = download_file(VOC_DATASET, shard_name, cache_dir)
        except Exception as exc:  # noqa: BLE001
            print(f"  gagal unduh {shard_name}: {exc}")
            continue
        with tarfile.open(shard_path, "r") as archive:
            members = {member.name: member for member in archive.getmembers()}
            for name, member in members.items():
                if not name.endswith(".cls"):
                    continue
                key = name[: -len(".cls")]
                image_name = f"{key}.webp"
                if image_name not in members:
                    continue
                raw = archive.extractfile(member)
                if raw is None:
                    continue
                try:
                    class_index = int(raw.read().decode("utf-8").strip())
                    class_name = classnames[class_index]
                except (ValueError, IndexError):
                    continue
                if class_name in VOC_EXCLUDED_CLASSES:
                    continue
                descriptors.append(
                    {
                        "key": f"voc_{class_name}_{key}",
                        "class": NON_WASTE_CLASS,
                        "source_class": class_name,
                        "shard": shard_path,
                        "member": image_name,
                    }
                )

    print(f"Kandidat negatif VOC: {len(descriptors)}")
    if limit and len(descriptors) > limit:
        descriptors = rng.sample(descriptors, limit)

    # Kelompokkan per shard agar tiap tar hanya dibuka sekali.
    by_shard: dict[Path, list[dict]] = defaultdict(list)
    for item in descriptors:
        by_shard[item["shard"]].append(item)

    for shard, items in by_shard.items():
        with tarfile.open(shard, "r") as archive:
            for item in tqdm(items, desc=f"VOC {shard.name}", leave=False):
                handle = archive.extractfile(item["member"])
                if handle is None:
                    continue
                item["bytes"] = handle.read()

    def save_one(item: dict, target: Path) -> None:
        with Image.open(io.BytesIO(item["bytes"])) as probe:
            save_jpeg(probe.convert("RGB"), target, size)

    summary = emit_items(descriptors, out_dir, rng, "voc", save_one)
    log_summary("voc", summary)
    source_classes = Counter(item["source_class"] for item in descriptors)
    return {
        "dataset": VOC_DATASET,
        "source_classes": dict(source_classes),
        "summary": summary,
    }


# ---------------------------------------------------------------------------
# Sumber 4: wajah manusia (negatif)
# ---------------------------------------------------------------------------
def prepare_faces(
    out_dir: Path,
    cache_dir: Path,
    rng: random.Random,
    size: int,
    limit: int,
) -> dict:
    from huggingface_hub import snapshot_download

    print(f"Mengunduh contoh wajah {FACES_DATASET} ...")
    local_dir = snapshot_download(
        repo_id=FACES_DATASET,
        repo_type="dataset",
        allow_patterns=["png_photos/*.png"],
        cache_dir=str(cache_dir),
    )
    photos = sorted(Path(local_dir).glob("png_photos/*.png"))
    if limit and len(photos) > limit:
        photos = rng.sample(photos, limit)

    items = [
        {
            "key": f"face_{path.stem}",
            "class": NON_WASTE_CLASS,
            "path": path,
        }
        for path in photos
    ]

    def save_one(item: dict, target: Path) -> None:
        with Image.open(item["path"]) as probe:
            save_jpeg(probe.convert("RGB"), target, size)

    summary = emit_items(items, out_dir, rng, "faces", save_one)
    log_summary("faces", summary)
    return {"dataset": FACES_DATASET, "summary": summary}


# ---------------------------------------------------------------------------
# Sumber 5: pakaian & sepatu (negatif benda utuh)
# ---------------------------------------------------------------------------
def prepare_textile_negatives(
    out_dir: Path,
    rng: random.Random,
    size: int,
    dataset_id: str,
    split: str,
    limit: int,
) -> dict:
    from datasets import load_dataset

    if limit <= 0:
        return {"skipped": "limit 0"}

    print(f"Memuat negatif pakaian/sepatu dari {dataset_id} ...")
    dataset = load_dataset(dataset_id, split=split)
    names = dataset.features["label"].names

    candidates: list[int] = []
    for index, label_id in enumerate(dataset["label"]):
        if names[label_id] in BASE_NEGATIVE_LABELS:
            candidates.append(index)

    if len(candidates) > limit:
        candidates = rng.sample(candidates, limit)
    print(f"Negatif pakaian/sepatu: {len(candidates)}")

    items = [
        {
            "key": f"textile_{index:06d}",
            "class": NON_WASTE_CLASS,
            "index": index,
        }
        for index in candidates
    ]

    def save_one(item: dict, target: Path) -> None:
        image = dataset[item["index"]]["image"]
        save_jpeg(image, target, size)

    summary = emit_items(items, out_dir, rng, "textile", save_one)
    log_summary("textile", summary)
    return {"dataset": dataset_id, "summary": summary}


# ---------------------------------------------------------------------------
# Sumber 6: TrashNet enhanced (sampah real-world tambahan)
# ---------------------------------------------------------------------------
def prepare_trashnet(
    out_dir: Path,
    rng: random.Random,
    size: int,
    limit_per_class: int,
) -> dict:
    from datasets import load_dataset

    print(f"Memuat dataset sampah tambahan {TRASHNET_DATASET} ...")
    dataset = load_dataset(TRASHNET_DATASET, split="train")
    names = dataset.features["label"].names
    print("Label sumber:", names)

    by_class: dict[str, list[int]] = defaultdict(list)
    skipped = Counter()
    for index, label_id in enumerate(tqdm(dataset["label"], desc="Membaca label trashnet")):
        source_label = names[label_id]
        target = TRASHNET_LABEL_MAP.get(source_label)
        if target is None:
            skipped[source_label] += 1
            continue
        by_class[target].append(index)

    print("Dibuang:", dict(skipped))

    items: list[dict] = []
    for class_name, indices in sorted(by_class.items()):
        picked = indices
        if limit_per_class and len(picked) > limit_per_class:
            picked = rng.sample(picked, limit_per_class)
        for index in picked:
            items.append(
                {
                    "key": f"trashnet_{index:06d}",
                    "class": class_name,
                    "index": index,
                }
            )

    def save_one(item: dict, target: Path) -> None:
        image = dataset[item["index"]]["image"]
        save_jpeg(image, target, size)

    summary = emit_items(items, out_dir, rng, "trashnet", save_one)
    log_summary("trashnet", summary)
    return {
        "dataset": TRASHNET_DATASET,
        "limit_per_class": limit_per_class,
        "summary": summary,
    }


# ---------------------------------------------------------------------------
# Sumber 7: TACO tambahan (gambar yang belum dipakai)
# ---------------------------------------------------------------------------
def prepare_taco_more(
    out_dir: Path,
    cache_dir: Path,
    rng: random.Random,
    size: int,
    max_images: int,
    crops_per_image: int,
) -> dict:
    from huggingface_hub import hf_hub_download

    cache_dir.mkdir(parents=True, exist_ok=True)
    print(f"Mengunduh anotasi TACO {TACO_DATASET} (tambah) ...")
    annotations_path = Path(
        hf_hub_download(
            repo_id=TACO_DATASET,
            filename="annotations.json",
            repo_type="dataset",
            cache_dir=str(cache_dir),
        )
    )
    data = json.loads(annotations_path.read_text(encoding="utf-8"))

    categories = {item["id"]: item for item in data.get("categories", [])}
    images = {item["id"]: item for item in data.get("images", [])}

    anns_by_image: dict[int, list[dict]] = defaultdict(list)
    for ann in data.get("annotations", []):
        category = categories.get(ann.get("category_id"))
        if category is None:
            continue
        mapped = map_taco_category(
            category.get("name", ""), category.get("supercategory", "")
        )
        if mapped is None:
            continue
        bbox = ann.get("bbox") or []
        if len(bbox) != 4:
            continue
        bbox_w, bbox_h = float(bbox[2]), float(bbox[3])
        image = images.get(ann.get("image_id"))
        if image is None:
            continue
        image_area = max(1.0, float(image.get("width", 1)) * float(image.get("height", 1)))
        if bbox_w < 32 or bbox_h < 32:
            continue
        if (bbox_w * bbox_h) / image_area < 0.004:
            continue
        anns_by_image[ann["image_id"]].append(
            {"bbox": bbox, "class": mapped, "id": ann.get("id")}
        )

    # Lewati gambar yang sudah pernah dipakai (ada file taco_scene_<id> atau taco_<id>_*)
    used_ids = set()
    for split in ("train", "val", "test"):
        for class_name in CLASSES:
            folder = out_dir / split / class_name
            if not folder.is_dir():
                continue
            for f in folder.glob("taco_*_*.jpg"):
                parts = f.stem.split("_")
                # taco_scene_00001 or taco_00001_123
                if len(parts) >= 3 and parts[1] == "scene":
                    try:
                        used_ids.add(int(parts[2]))
                    except ValueError:
                        pass
                elif len(parts) >= 3:
                    try:
                        used_ids.add(int(parts[1]))
                    except ValueError:
                        pass

    usable_ids = sorted([i for i in anns_by_image if i not in used_ids])
    print(f"Gambar TACO belum dipakai: {len(usable_ids)} (sudah dipakai: {len(used_ids)})")
    if max_images and len(usable_ids) > max_images:
        usable_ids = rng.sample(usable_ids, max_images)

    items: list[dict] = []
    for image_id in usable_ids:
        image_info = images[image_id]
        file_name = image_info["file_name"]
        anns = anns_by_image[image_id]

        area_by_class: dict[str, float] = defaultdict(float)
        for ann in anns:
            area_by_class[ann["class"]] += float(ann["bbox"][2]) * float(ann["bbox"][3])
        dominant = max(area_by_class, key=area_by_class.get)
        items.append(
            {
                "key": f"taco_scene_{image_id:05d}",
                "class": dominant,
                "file_name": file_name,
                "bbox": None,
                "image_id": image_id,
            }
        )

        anns_sorted = sorted(
            anns, key=lambda a: float(a["bbox"][2]) * float(a["bbox"][3]), reverse=True
        )
        for ann in anns_sorted[:crops_per_image]:
            items.append(
                {
                    "key": f"taco_{image_id:05d}_{ann['id']}",
                    "class": ann["class"],
                    "file_name": file_name,
                    "bbox": ann["bbox"],
                    "image_id": image_id,
                }
            )

    needed_files = sorted({item["file_name"] for item in items})
    file_to_meta = {meta["file_name"]: meta for meta in images.values()}
    image_metas = [file_to_meta[name] for name in needed_files if name in file_to_meta]
    print(f"Mengunduh {len(image_metas)} gambar TACO tambahan ...")
    local_paths = download_taco_images(image_metas, cache_dir)

    def save_one(item: dict, target: Path) -> None:
        path = local_paths.get(item["file_name"])
        if path is None:
            raise FileNotFoundError(item["file_name"])
        with Image.open(path) as probe:
            image = probe.convert("RGB")
        if item["bbox"] is not None:
            image = crop_with_padding(image, item["bbox"])
        save_jpeg(image, target, size)

    summary = emit_items(items, out_dir, rng, "taco_more", save_one)
    log_summary("taco_more", summary)
    return {
        "dataset": TACO_DATASET,
        "images_used": len(usable_ids),
        "summary": summary,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="training/data")
    parser.add_argument("--cache", default=str(DEFAULT_CACHE))
    parser.add_argument(
        "--sources",
        default="all",
        help="Daftar sumber dipisah koma: base,taco,voc,faces,textile atau all.",
    )
    parser.add_argument("--dataset", default=BASE_DATASET)
    parser.add_argument("--split", default="train")
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--taco-max-images", type=int, default=800)
    parser.add_argument("--taco-crops-per-image", type=int, default=6)
    parser.add_argument("--taco-more-max-images", type=int, default=700)
    parser.add_argument("--voc-limit", type=int, default=2000)
    parser.add_argument("--voc-shards", type=int, default=4)
    parser.add_argument("--faces-limit", type=int, default=120)
    parser.add_argument("--textile-negatives", type=int, default=1200)
    parser.add_argument("--trashnet-limit-per-class", type=int, default=700)
    args = parser.parse_args()

    out_dir = Path(args.out).resolve()
    cache_dir = Path(args.cache).resolve()

    known = {"base", "taco", "voc", "faces", "textile", "trashnet", "taco_more"}
    if args.sources.strip().lower() == "all":
        requested = ["base", "taco", "voc", "faces", "textile"]
    elif args.sources.strip().lower() == "all_plus":
        requested = ["base", "taco", "voc", "faces", "textile", "trashnet", "taco_more"]
    else:
        requested = [
            part.strip().lower() for part in args.sources.split(",") if part.strip()
        ]
    unknown = set(requested) - known
    if unknown:
        raise SystemExit(f"Sumber tidak dikenal: {sorted(unknown)}")

    manifest = prepare_out_dir(out_dir, args.force)
    completed = manifest["sources"]
    dataset_ready = existing_base_ready(out_dir)

    # Di folder lama, dataset dasar sudah ada tetapi belum punya manifest.
    if dataset_ready and "base" not in completed:
        completed["base"] = {"note": "sudah ada sebelum manifest dibuat"}
        print("Dataset dasar yang ada terdeteksi; base dilewati.")
        requested = [source for source in requested if source != "base"]

    print("Sumber yang dijalankan:", ", ".join(requested))
    print("Ukuran gambar:", args.size)

    for source in requested:
        if source in completed:
            print(f"Lewati {source} (sudah selesai).")
            continue

        started = time.time()
        # RNG terpisah per sumber: hasil split tidak berubah walau sumber
        # lain dilewati/diulang.
        source_rng = random.Random(f"{args.seed}:{source}")
        try:
            if source == "base":
                if dataset_ready:
                    info = {"note": "sudah ada"}
                else:
                    info = prepare_base(
                        out_dir, source_rng, args.size, args.dataset, args.split
                    )
            elif source == "taco":
                info = prepare_taco(
                    out_dir,
                    cache_dir / "taco",
                    source_rng,
                    args.size,
                    args.taco_max_images,
                    args.taco_crops_per_image,
                )
            elif source == "voc":
                info = prepare_voc(
                    out_dir,
                    cache_dir / "voc",
                    source_rng,
                    args.size,
                    args.voc_limit,
                    args.voc_shards,
                )
            elif source == "faces":
                info = prepare_faces(
                    out_dir,
                    cache_dir / "faces",
                    source_rng,
                    args.size,
                    args.faces_limit,
                )
            elif source == "trashnet":
                info = prepare_trashnet(
                    out_dir,
                    source_rng,
                    args.size,
                    args.trashnet_limit_per_class,
                )
            elif source == "taco_more":
                info = prepare_taco_more(
                    out_dir,
                    cache_dir / "taco",
                    source_rng,
                    args.size,
                    args.taco_more_max_images,
                    args.taco_crops_per_image,
                )
            else:
                info = prepare_textile_negatives(
                    out_dir,
                    source_rng,
                    args.size,
                    args.dataset,
                    args.split,
                    args.textile_negatives,
                )
        except Exception as exc:  # noqa: BLE001 - lanjut ke sumber berikutnya
            print(f"GAGAL menyiapkan {source}: {exc}")
            continue

        info["elapsed_seconds"] = round(time.time() - started, 1)
        completed[source] = info
        write_manifest(out_dir, manifest)
        ensure_class_dirs(out_dir)
        print(f"Selesai {source} dalam {info['elapsed_seconds']} detik.")

    ensure_class_dirs(out_dir)
    write_manifest(out_dir, manifest)

    print("\nRingkasan akhir:")
    print(json.dumps(manifest.get("counts", {}), indent=2, ensure_ascii=False))
    print(f"Total gambar: {manifest.get('total', 0)}")
    print(f"Manifest: {out_dir / 'sources.json'}")


if __name__ == "__main__":
    main()



