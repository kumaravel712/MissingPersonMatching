"""Image validation and quality checks."""
import io
from dataclasses import dataclass, field

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG": "jpg", "PNG": "png"}
MAX_PIXELS = 25_000_000  # protects against decompression bombs


class ImageValidationError(ValueError):
    """Raised when an upload is not an acceptable image."""


@dataclass
class ValidatedImage:
    bgr: np.ndarray          # OpenCV image (H, W, 3)
    extension: str           # "jpg" or "png"
    data: bytes              # re-encoded, metadata-stripped bytes safe to store


def validate_image(raw: bytes, max_bytes: int) -> ValidatedImage:
    """Check size, real file content (not the file name) and dimensions.

    The image is decoded and re-encoded, which strips EXIF metadata (e.g. GPS) and
    neutralises most malformed-file tricks.
    """
    if not raw:
        raise ImageValidationError("The uploaded file is empty.")
    if len(raw) > max_bytes:
        raise ImageValidationError(f"File is too large (limit {max_bytes // (1024 * 1024)} MB).")
    try:
        with Image.open(io.BytesIO(raw)) as probe:
            fmt = probe.format
            if fmt not in ALLOWED_FORMATS:
                raise ImageValidationError("Only JPEG and PNG images are accepted.")
            if probe.width * probe.height > MAX_PIXELS:
                raise ImageValidationError("Image dimensions are too large.")
            probe.load()
            rgb = probe.convert("RGB")
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ImageValidationError("The file is not a valid image.")
    ext = ALLOWED_FORMATS[fmt]
    out = io.BytesIO()
    rgb.save(out, format=fmt)
    bgr = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2BGR)
    return ValidatedImage(bgr=bgr, extension=ext, data=out.getvalue())


def blur_score(bgr: np.ndarray) -> float:
    """Variance of the Laplacian: higher = sharper."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


@dataclass
class QualityReport:
    warnings: list[str] = field(default_factory=list)


def assess_face_quality(face_bgr: np.ndarray, min_face_px: int, blur_threshold: float) -> QualityReport:
    report = QualityReport()
    h, w = face_bgr.shape[:2]
    if min(h, w) < min_face_px:
        report.warnings.append("Face is small / low resolution; results may be unreliable.")
    if blur_score(face_bgr) < blur_threshold:
        report.warnings.append("Image looks blurry; results may be unreliable.")
    return report
