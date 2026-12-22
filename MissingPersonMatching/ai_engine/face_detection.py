"""Face detection. Primary: YuNet (MIT). Fallback: OpenCV Haar cascade (Apache-2.0, bundled)."""
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np


@dataclass
class DetectedFace:
    box: tuple[int, int, int, int]            # x, y, w, h
    score: float
    landmarks: np.ndarray | None = None       # 5x2 (eyes, nose, mouth corners) if available


class FaceDetector(Protocol):
    name: str
    def detect(self, bgr: np.ndarray) -> list[DetectedFace]: ...


class YuNetDetector:
    name = "yunet_2023mar"

    def __init__(self, model_path: Path, score_threshold: float = 0.8):
        self._model_path = str(model_path)
        self._thr = score_threshold

    def detect(self, bgr: np.ndarray) -> list[DetectedFace]:
        h, w = bgr.shape[:2]
        # Create per call: the detector holds the input size, so this stays thread-safe.
        det = cv2.FaceDetectorYN.create(self._model_path, "", (w, h), self._thr, 0.3, 5000)
        _, faces = det.detect(bgr)
        results = []
        if faces is not None:
            for f in faces:
                x, y, fw, fh = [int(v) for v in f[:4]]
                results.append(DetectedFace((max(x, 0), max(y, 0), fw, fh), float(f[14]),
                                            f[4:14].reshape(5, 2).astype(np.float32)))
        return sorted(results, key=lambda r: r.box[2] * r.box[3], reverse=True)


class HaarDetector:
    """Fallback that needs no download. Less accurate and gives no landmarks."""
    name = "haar_frontalface"

    def __init__(self):
        self._cascade = cv2.CascadeClassifier(
            str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"))

    def detect(self, bgr: np.ndarray) -> list[DetectedFace]:
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        boxes = self._cascade.detectMultiScale(gray, 1.1, 6, minSize=(40, 40))
        results = [DetectedFace(tuple(int(v) for v in b), 1.0) for b in boxes]
        return sorted(results, key=lambda r: r.box[2] * r.box[3], reverse=True)


def crop_face(bgr: np.ndarray, face: DetectedFace, margin: float = 0.15) -> np.ndarray:
    x, y, w, h = face.box
    mx, my = int(w * margin), int(h * margin)
    x0, y0 = max(x - mx, 0), max(y - my, 0)
    x1, y1 = min(x + w + mx, bgr.shape[1]), min(y + h + my, bgr.shape[0])
    return bgr[y0:y1, x0:x1]
