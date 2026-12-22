"""Loads detector/embedder once. Embedder needs the downloaded SFace file."""
from functools import lru_cache

from ai_engine.face_detection import FaceDetector, HaarDetector, YuNetDetector
from ai_engine.face_embedding import FaceEmbedder, SFaceEmbedder
from backend.config import get_settings

YUNET_FILE = "face_detection_yunet_2023mar.onnx"
SFACE_FILE = "face_recognition_sface_2021dec.onnx"


class ModelsUnavailableError(RuntimeError):
    pass


@lru_cache
def get_detector() -> FaceDetector:
    path = get_settings().model_dir / YUNET_FILE
    return YuNetDetector(path) if path.exists() else HaarDetector()


@lru_cache
def get_embedder() -> FaceEmbedder:
    path = get_settings().model_dir / SFACE_FILE
    if not path.exists():
        raise ModelsUnavailableError(
            "Face model not found. Run: python scripts/download_models.py "
            "(Docker does this automatically at start-up).")
    return SFaceEmbedder(path)
