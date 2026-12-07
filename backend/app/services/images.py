"""Validasi berkas gambar yang diunggah ke endpoint klasifikasi."""

from io import BytesIO

from fastapi import HTTPException, UploadFile
from PIL import Image

from app.core.config import MAX_UPLOAD_BYTES

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
FORMAT_SUFFIX = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
READ_CHUNK_BYTES = 1024 * 1024


async def read_upload(upload: UploadFile) -> bytes:
    """Baca unggahan bertahap dan hentikan bila melewati batas ukuran.

    Middleware hanya memeriksa Content-Length; klien bisa mengirim body
    tanpa header itu (chunked), jadi ukuran tetap dibatasi di sini.
    """
    chunks: list[bytes] = []
    total = 0

    while True:
        chunk = await upload.read(READ_CHUNK_BYTES)
        if not chunk:
            break

        total += len(chunk)
        if total > MAX_UPLOAD_BYTES:
            max_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail={
                    "code": "FILE_TOO_LARGE",
                    "message": f"Ukuran gambar melebihi batas {max_mb} MB.",
                },
            )
        chunks.append(chunk)

    return b"".join(chunks)



def validate_image(data: bytes, content_type: str | None = None) -> str:
    """Validasi isi gambar dan kembalikan ekstensi kanonik (jpg/png/webp).

    Raises:
        HTTPException: 400 bila berkas bukan gambar yang didukung,
            413 bila melebihi batas ukuran.
    """
    if not data:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "EMPTY_FILE",
                "message": "Berkas gambar kosong.",
            },
        )

    if len(data) > MAX_UPLOAD_BYTES:
        max_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail={
                "code": "FILE_TOO_LARGE",
                "message": f"Ukuran gambar melebihi batas {max_mb} MB.",
            },
        )

    if content_type and not content_type.lower().startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "UNSUPPORTED_FILE",
                "message": "Berkas harus berupa gambar JPG, PNG, atau WebP.",
            },
        )

    try:
        # verify() memastikan berkas benar-benar gambar, bukan sekadar
        # Content-Type yang dipalsukan.
        with Image.open(BytesIO(data)) as probe:
            probe.verify()

        with Image.open(BytesIO(data)) as image:
            image_format = (image.format or "").upper()
            width, height = image.size
    except Exception as exc:  # noqa: BLE001 - semua kegagalan baca = 400
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_IMAGE",
                "message": "Format gambar tidak didukung atau berkas rusak.",
            },
        ) from exc

    if image_format not in ALLOWED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "UNSUPPORTED_FORMAT",
                "message": "Gunakan gambar JPG, PNG, atau WebP.",
            },
        )

    if width < 16 or height < 16:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "IMAGE_TOO_SMALL",
                "message": "Resolusi gambar terlalu kecil.",
            },
        )

    return FORMAT_SUFFIX[image_format]
