"""High-level pipeline: image bytes -> validated -> one face -> embedding."""
from dataclasses import dataclass, field

import numpy as np

from ai_engine.face_detection import FaceDetector, crop_face
from ai_engine.face_embedding import FaceEmbedder
from ai_engine.preprocessing import ValidatedImage, assess_face_quality


class NoFaceError(ValueError):
    pass


@dataclass
class FaceResult:
    embedding: np.ndarray
    warnings: list[str] = field(default_factory=list)
    faces_found: int = 1


def extract_embedding(img: ValidatedImage, detector: FaceDetector, embedder: FaceEmbedder,
                      min_face_px: int, blur_threshold: float) -> FaceResult:
    """Uses the LARGEST face and warns if several were found (safe default)."""
    faces = detector.detect(img.bgr)
    if not faces:
        raise NoFaceError("No face detected. Use a clear, front-facing photo.")
    warnings = []
    if len(faces) > 1:
        warnings.append(f"{len(faces)} faces detected; only the largest was used.")
    face = faces[0]
    warnings += assess_face_quality(crop_face(img.bgr, face), min_face_px, blur_threshold).warnings
    return FaceResult(embedder.embed(img.bgr, face), warnings, len(faces))
