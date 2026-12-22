"""Download OpenCV Zoo models (YuNet: MIT, SFace: Apache-2.0) and verify SHA-256.

Usage: python scripts/download_models.py
Exit code 0 even if a download fails when run with --soft (used by Docker start-up).
"""
import hashlib
import os
import sys
import urllib.request
from pathlib import Path

MODEL_DIR = Path(os.environ.get("MODEL_DIR", Path(__file__).resolve().parent.parent / "models"))

MODELS = {
    "face_detection_yunet_2023mar.onnx": {
        "sha256": "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
        "urls": [
            "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
            "https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx",
        ],
    },
    "face_recognition_sface_2021dec.onnx": {
        "sha256": "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
        "urls": [
            "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx",
            "https://huggingface.co/opencv/face_recognition_sface/resolve/main/face_recognition_sface_2021dec.onnx",
        ],
    },
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(name: str, info: dict, allow_unverified: bool) -> bool:
    dest = MODEL_DIR / name
    if dest.exists() and sha256(dest) == info["sha256"]:
        print(f"[ok] {name} already present")
        return True
    for url in info["urls"]:
        try:
            print(f"Downloading {name} from {url}")
            tmp = dest.with_suffix(".part")
            urllib.request.urlretrieve(url, tmp)
            digest = sha256(tmp)
            if digest != info["sha256"] and not allow_unverified:
                print(f"  hash mismatch ({digest}); discarded")
                tmp.unlink(missing_ok=True)
                continue
            tmp.replace(dest)
            print(f"[ok] saved {dest}")
            return True
        except Exception as exc:  # network errors etc.
            print(f"  failed: {exc}")
    return False


def main() -> int:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    allow = os.environ.get("ALLOW_UNVERIFIED_MODELS", "false").lower() == "true"
    ok = all([fetch(n, i, allow) for n, i in MODELS.items()])
    if not ok:
        print("Some models could not be downloaded. Search will be unavailable until they are.")
    return 0 if ok or "--soft" in sys.argv else 1


if __name__ == "__main__":
    sys.exit(main())
