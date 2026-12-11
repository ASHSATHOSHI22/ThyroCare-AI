"""
Secure ultrasound image upload validation, decoding, orientation handling,
and private storage utilities.
"""
from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import Any, Tuple

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_FORMATS = {"JPEG", "PNG"}

# Prevent Pillow decompression bombs on huge images while supporting clinical ultrasounds
Image.MAX_IMAGE_PIXELS = 4096 * 4096 * 2


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails security, format, or dimension validation."""


def validate_and_save_ultrasound(
    file_storage: Any,
    originals_dir: Path,
    max_bytes: int = 10 * 1024 * 1024,
    min_dim: int = 32,
    max_dim: int = 4096,
) -> Tuple[str, str, int, Tuple[int, int]]:
    """
    Validate file extension, magic bytes, image decoding/corruption, size, and pixel dimensions.
    Preserves original pixel distribution unless EXIF orientation requires transposition.

    Returns:
        (saved_filename, absolute_path, size_bytes, (width, height))
    """
    if file_storage is None or not getattr(file_storage, "filename", ""):
        raise ImageValidationError("No ultrasound image file was provided.")

    raw_name = str(file_storage.filename)
    ext = raw_name.rsplit(".", 1)[-1].lower() if "." in raw_name else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ImageValidationError(
            "Unsupported file extension. Only JPG, JPEG, and PNG ultrasound images are allowed."
        )

    stream = file_storage.stream
    stream.seek(0)
    raw_bytes = stream.read(max_bytes + 1)
    if not raw_bytes:
        raise ImageValidationError("Uploaded file is empty.")
    if len(raw_bytes) > max_bytes:
        raise ImageValidationError(
            f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB."
        )

    # Check magic bytes before decoding
    is_jpeg = raw_bytes[:3] == b"\xff\xd8\xff"
    is_png = raw_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    if not (is_jpeg or is_png):
        raise ImageValidationError(
            "File content does not match valid JPEG or PNG image headers."
        )

    # First pass: structural verification
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img_verify:
            img_format = (img_verify.format or "").upper()
            if img_format not in ALLOWED_FORMATS:
                raise ImageValidationError("Invalid decoded image format. Only JPEG and PNG are permitted.")
            img_verify.verify()
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(f"Corrupted or unreadable image file: {exc}") from exc

    # Second pass: full pixel decode & EXIF orientation check
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.load()
            exif = img.getexif()
            orientation = exif.get(274, 1) if exif else 1
            needs_transpose = orientation != 1
            if needs_transpose:
                img = ImageOps.exif_transpose(img)
            width, height = img.size
            if width < min_dim or height < min_dim or width > max_dim or height > max_dim:
                raise ImageValidationError(
                    f"Image dimensions ({width}x{height}) must be between {min_dim}x{min_dim} and {max_dim}x{max_dim} pixels."
                )

            originals_dir.mkdir(parents=True, exist_ok=True)
            canonical_ext = "png" if img_format == "PNG" else "jpg"
            unique_name = f"{uuid.uuid4().hex}.{canonical_ext}"
            dest_path = originals_dir / unique_name

            if needs_transpose:
                # Re-save transposed image so pixel coordinates match displayed image
                rgb = img.convert("RGB") if img.mode not in ("RGB", "L") else img
                rgb.save(dest_path, format="PNG" if canonical_ext == "png" else "JPEG", quality=95)
            else:
                # Preserve exact original bytes so inference matches notebook pixel distribution identically
                dest_path.write_bytes(raw_bytes)
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(f"Failed to decode image pixel data: {exc}") from exc

    return unique_name, str(dest_path), len(raw_bytes), (int(width), int(height))
