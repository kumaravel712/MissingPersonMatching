import numpy as np
import pytest

from ai_engine.face_detection import HaarDetector
from ai_engine.model_loader import SFACE_FILE, YUNET_FILE
from ai_engine.preprocessing import ImageValidationError, assess_face_quality, blur_score, validate_image
from backend.config import BASE_DIR
from tests.conftest import blank_image, synthetic_identity


def test_validate_image_accepts_and_reencodes():
    v = validate_image(synthetic_identity(1), 5 * 1024 * 1024)
    assert v.extension == "jpg" and v.bgr.shape == (160, 160, 3)


def test_validate_image_rejects_garbage():
    for bad in (b"", b"hello", b"\x89PNG\r\n\x1a\n" + b"junk"):
        with pytest.raises(ImageValidationError):
            validate_image(bad, 1024 * 1024)


def test_haar_fallback_finds_no_face_in_blank_and_noise():
    det = HaarDetector()
    assert det.detect(np.full((200, 200, 3), 128, np.uint8)) == []
    noise = np.random.RandomState(0).randint(0, 255, (200, 200, 3)).astype(np.uint8)
    assert det.detect(noise) == []


def test_blur_detection():
    sharp = validate_image(synthetic_identity(2), 10**7).bgr
    flat = validate_image(blank_image(), 10**7).bgr
    assert blur_score(sharp) > blur_score(flat)
    assert any("blurry" in w for w in assess_face_quality(flat, 10, 60.0).warnings)
    assert any("small" in w for w in assess_face_quality(flat, 500, 0.0).warnings)


MODELS_PRESENT = all((BASE_DIR / "models" / f).exists() for f in (YUNET_FILE, SFACE_FILE))


@pytest.mark.skipif(not MODELS_PRESENT, reason="Run scripts/download_models.py first, then add a CONSENTED face photo.")
def test_real_models_load():
    from ai_engine.model_loader import get_detector, get_embedder
    assert get_detector().name.startswith("yunet")
    assert get_embedder().model_id == "sface_2021dec"
