"""Face embeddings behind a small interface so the model can be swapped."""
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np

from ai_engine.face_detection import DetectedFace


class FaceEmbedder(Protocol):
    model_id: str
    def embed(self, bgr: np.ndarray, face: DetectedFace) -> np.ndarray: ...


class SFaceEmbedder:
    """SFace (Apache-2.0) via OpenCV: 112x112 aligned face -> 128-d vector."""
    model_id = "sface_2021dec"

    def __init__(self, model_path: Path):
        self._model_path = str(model_path)
        self._rec = cv2.FaceRecognizerSF.create(self._model_path, "")

    def embed(self, bgr: np.ndarray, face: DetectedFace) -> np.ndarray:
        if face.landmarks is not None:
            x, y, w, h = face.box
            row = np.concatenate([[x, y, w, h], face.landmarks.reshape(-1), [face.score]]).astype(np.float32)
            aligned = self._rec.alignCrop(bgr, row)
        else:  # fallback detector without landmarks: plain crop + resize (lower quality)
            x, y, w, h = face.box
            crop = bgr[max(y, 0):y + h, max(x, 0):x + w]
            aligned = cv2.resize(crop, (112, 112))
        vec = self._rec.feature(aligned).flatten().astype(np.float32)
        return vec / (np.linalg.norm(vec) + 1e-12)
