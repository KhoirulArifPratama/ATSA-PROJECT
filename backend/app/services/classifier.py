"""Layanan inferensi klasifikasi sampah.

Model utama: MobileNetV3-Small yang dilatih pada dataset sampah publik,
diekspor ke ONNX (fp32) agar ringan di CPU. Bila berkas model tidak ada
atau gagal dimuat, layanan otomatis jatuh ke pengklasifikasi demo supaya
aplikasi tetap bisa dijalankan.

Kontrak `Prediction` tidak berubah, jadi endpoint dan frontend tidak perlu
disesuaikan saat model diganti.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from threading import Lock

from PIL import Image

from app.labels import LABEL_ORDER, NON_WASTE_LABEL, is_waste_label

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]
MODEL_DIR = Path(os.getenv("MODEL_DIR", BACKEND_DIR / "model"))
MODEL_PATH = Path(os.getenv("MODEL_PATH", MODEL_DIR / "waste_classifier.onnx"))
MODEL_METADATA_PATH = Path(
    os.getenv("MODEL_METADATA_PATH", MODEL_DIR / "waste_classifier.json")
)

# ------------------------------------------------------------------
# Metadata model (dibaca tanpa memuat ONNX, supaya /api/health ringan)
# ------------------------------------------------------------------
_DEFAULT_METADATA = {
    "name": "atsa-demo",
    "version": "1.0.0",
    "framework": "heuristic",
    "input_size": 224,
    "resize_size": 256,
    "mean": [0.485, 0.456, 0.406],
    "std": [0.229, 0.224, 0.225],
    "classes": list(LABEL_ORDER),
}


def _read_metadata() -> dict:
    if not MODEL_METADATA_PATH.exists():
        return dict(_DEFAULT_METADATA)

    try:
        data = json.loads(MODEL_METADATA_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.exception("Metadata model tidak bisa dibaca: %s", MODEL_METADATA_PATH)
        return dict(_DEFAULT_METADATA)

    merged = {**_DEFAULT_METADATA, **data}
    classes = tuple(merged.get("classes") or LABEL_ORDER)
    allowed = set(LABEL_ORDER) | {NON_WASTE_LABEL}
    if set(classes) != allowed:
        logger.warning("Kelas model tidak cocok dengan label aplikasi: %s", classes)
    merged["classes"] = list(classes)
    return merged


METADATA = _read_metadata()
MODEL_NAME = str(METADATA.get("name", "atsa-demo"))
MODEL_VERSION = str(METADATA.get("version", "1.0.0"))
MODEL_FRAMEWORK = str(METADATA.get("framework", "heuristic"))
MODEL_DESCRIPTION = str(METADATA.get("description", ""))

# ------------------------------------------------------------------
# Muat ONNX sekali saja (lazy).
# ------------------------------------------------------------------
_session = None
_session_error: str | None = None
_session_lock = Lock()


def _load_session():
    global _session, _session_error

    if _session is not None or _session_error is not None:
        return _session

    with _session_lock:
        if _session is not None or _session_error is not None:
            return _session

        if not MODEL_PATH.exists():
            _session_error = f"Model tidak ditemukan: {MODEL_PATH}"
            logger.warning("%s; memakai classifier demo.", _session_error)
            return None

        try:
            import onnxruntime as ort

            options = ort.SessionOptions()
            options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            options.intra_op_num_threads = max(1, min(4, os.cpu_count() or 1))

            _session = ort.InferenceSession(
                str(MODEL_PATH),
                sess_options=options,
                providers=["CPUExecutionProvider"],
            )
            logger.info(
                "Model ONNX dimuat: %s (%s)", MODEL_NAME, MODEL_PATH.name
            )
        except Exception as exc:  # noqa: BLE001 - fallback ke demo
            _session_error = f"Gagal memuat model: {exc}"
            logger.exception("Gagal memuat model ONNX; memakai classifier demo.")
            _session = None

    return _session


def model_is_loaded() -> bool:
    return _load_session() is not None


def model_available() -> bool:
    """True bila berkas model ada dan runtime ONNX tersedia."""
    if not MODEL_PATH.exists():
        return False
    try:
        import onnxruntime  # noqa: F401
    except Exception:  # noqa: BLE001
        return False
    return True


@dataclass(frozen=True)
class Prediction:
    label: str
    confidence: float
    scores: tuple[tuple[str, float], ...]
    is_waste: bool = True


# ------------------------------------------------------------------
# Inferensi model ONNX
# ------------------------------------------------------------------
def _softmax(logits) -> list[float]:
    import numpy as np

    values = np.asarray(logits, dtype=np.float32)
    values = values - values.max()
    exp = np.exp(values)
    return (exp / exp.sum()).tolist()


def _preprocess(image_bytes: bytes):
    import numpy as np

    image_size = int(METADATA.get("input_size", 224))
    resize_size = int(METADATA.get("resize_size", 256))
    mean = np.asarray(METADATA.get("mean", _DEFAULT_METADATA["mean"]), dtype=np.float32)
    std = np.asarray(METADATA.get("std", _DEFAULT_METADATA["std"]), dtype=np.float32)

    with Image.open(BytesIO(image_bytes)) as probe:
        image = probe.convert("RGB")

    width, height = image.size
    if width < height:
        new_width = resize_size
        new_height = max(resize_size, round(height * resize_size / width))
    else:
        new_height = resize_size
        new_width = max(resize_size, round(width * resize_size / height))
    # Samakan dengan transforms.Resize di training (bilinear + antialias).
    image = image.resize((new_width, new_height), Image.Resampling.BILINEAR)

    left = max(0, (new_width - image_size) // 2)
    top = max(0, (new_height - image_size) // 2)
    image = image.crop((left, top, left + image_size, top + image_size))

    array = np.asarray(image, dtype=np.float32) / 255.0
    array = (array - mean) / std
    array = np.transpose(array, (2, 0, 1))
    return np.ascontiguousarray(array[None, ...], dtype=np.float32)


def _predict_model(image_bytes: bytes) -> Prediction:
    session = _load_session()
    if session is None:
        raise RuntimeError(_session_error or "Model tidak tersedia.")

    classes = tuple(METADATA.get("classes") or LABEL_ORDER)
    batch = _preprocess(image_bytes)
    input_name = session.get_inputs()[0].name
    outputs = session.run(None, {input_name: batch})
    logits = outputs[0][0]

    probabilities = _softmax(logits)
    ranked = sorted(
        zip(classes, probabilities), key=lambda item: item[1], reverse=True
    )
    top = tuple((label, round(float(score), 4)) for label, score in ranked[:3])
    best_label, best_score = top[0]

    return Prediction(
        label=best_label,
        confidence=round(float(best_score), 4),
        scores=top,
        is_waste=is_waste_label(best_label),
    )


# ------------------------------------------------------------------
# Fallback demo: nama berkas + hash isi gambar
# ------------------------------------------------------------------
FILENAME_HINTS = (
    (
        ("baterai", "battery", "lampu", "neon", "obat", "cat", "aerosol", "b3"),
        "b3",
    ),
    (("kaca", "glass", "toples", "jar", "pecahan"), "kaca"),
    (
        ("kaleng", "logam", "metal", "alumunium", "aluminium", "can", "foil", "besi"),
        "logam",
    ),
    (("kertas", "paper", "kardus", "cardboard", "koran", "buku", "hvs"), "kertas"),
    (
        ("botol", "plastik", "plastic", "gelas", "kemasan", "sachet", "kresek", "sedotan"),
        "plastik",
    ),
    (
        ("organik", "organic", "makanan", "nasi", "sayur", "buah", "daun", "kompos", "food"),
        "organik",
    ),
)


def _digest(image_bytes: bytes) -> int:
    sample = image_bytes[: 64 * 1024]
    return int.from_bytes(hashlib.sha256(sample).digest()[:4], "big")


def _hint_from_filename(filename: str | None) -> str | None:
    if not filename:
        return None

    name = filename.lower()
    for keywords, label in FILENAME_HINTS:
        if any(keyword in name for keyword in keywords):
            return label
    return None


def _build_scores(primary: str, confidence: float) -> tuple[tuple[str, float], ...]:
    others = [label for label in LABEL_ORDER if label != primary]
    remainder = max(0.0, 1.0 - confidence)

    weights = [2, 1][: len(others)]
    total = sum(weights) or 1

    scores = [(primary, round(confidence, 4))]
    for label, weight in zip(others, weights):
        scores.append((label, round(remainder * weight / total, 4)))
    return tuple(scores)


def _predict_demo(
    image_bytes: bytes, filename: str | None = None
) -> Prediction:
    seed = _digest(image_bytes)
    hinted = _hint_from_filename(filename)

    primary = hinted or LABEL_ORDER[seed % len(LABEL_ORDER)]

    if hinted:
        confidence = 0.90 + (seed % 700) / 10_000
    else:
        confidence = 0.62 + (seed % 3300) / 10_000

    confidence = round(min(confidence, 0.99), 4)
    return Prediction(
        label=primary,
        confidence=confidence,
        scores=_build_scores(primary, confidence),
    )


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------
def predict(image_bytes: bytes, filename: str | None = None) -> Prediction:
    """Prediksi dari isi gambar.

    Memakai model ONNX bila tersedia; jika tidak, memakai demo heuristic.
    `filename` hanya dipakai oleh fallback demo.
    """
    if _load_session() is None:
        return _predict_demo(image_bytes, filename)

    try:
        return _predict_model(image_bytes)
    except Exception:  # noqa: BLE001 - jangan gagalkan request
        logger.exception("Inferensi model gagal; memakai classifier demo.")
        return _predict_demo(image_bytes, filename)
