"""Test setup: temp database/uploads, and a FAKE face detector/embedder.

The fakes work on synthetic images only. They let us test the application logic
(auth, validation, ranking, review) without real faces or downloaded models.
"""
import os
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="mpm_tests_")
os.environ["SECRET_KEY"] = "test-secret-key-" + "x" * 32
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(_tmp) / "test.db").as_posix()
os.environ["UPLOAD_DIR"] = str(Path(_tmp) / "uploads")
os.environ["MODEL_DIR"] = str(Path(_tmp) / "models")
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["ADMIN_PASSWORD"] = "AdminPass12345"

import io  # noqa: E402

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from ai_engine.face_detection import DetectedFace  # noqa: E402
from backend.main import app  # noqa: E402
from database import models  # noqa: E402,F401
from database.database import Base, engine  # noqa: E402


class FakeDetector:
    name = "fake"
    faces_to_return = 1  # tests change this to simulate multiple faces

    def detect(self, bgr):
        if bgr.std() < 1:  # blank image => no face
            return []
        h, w = bgr.shape[:2]
        return [DetectedFace((0, 0, w, h), 1.0)] * FakeDetector.faces_to_return


class FakeEmbedder:
    model_id = "fake_test_embedder"

    def embed(self, bgr, face):
        g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        v = cv2.resize(g, (16, 16), interpolation=cv2.INTER_AREA).astype(np.float32).flatten()
        v -= v.mean()
        return v / (np.linalg.norm(v) + 1e-9)


def synthetic_identity(seed: int, noise: float = 0.0, size: int = 160) -> bytes:
    """A smooth random pattern per 'identity'; noise simulates a different photo of them."""
    rng = np.random.RandomState(seed)
    base = cv2.resize(rng.rand(8, 8).astype(np.float32), (size, size), interpolation=cv2.INTER_CUBIC)
    if noise:
        base = base + np.random.RandomState(seed + 999).randn(size, size).astype(np.float32) * noise
    # sharp edges so the blur check passes
    base += (np.indices((size, size)).sum(0) % 8 < 4) * 0.2
    img = (np.clip(base, 0, 1) * 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(np.stack([img] * 3, -1)).save(buf, format="JPEG", quality=95)
    return buf.getvalue()


def blank_image() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (160, 160), (120, 120, 120)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture(autouse=True)
def fresh_db(monkeypatch):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    from backend.services.users import ensure_admin
    from database.database import SessionLocal
    with SessionLocal() as db:
        ensure_admin(db, "admin", "admin@example.com", "AdminPass12345")
    det, emb = FakeDetector(), FakeEmbedder()
    for mod in ("backend.api.persons", "backend.api.matching"):
        monkeypatch.setattr(f"{mod}.get_detector", lambda d=det: d)
        monkeypatch.setattr(f"{mod}.get_embedder", lambda e=emb: e)
    FakeDetector.faces_to_return = 1
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _login(client, username, password):
    r = client.post("/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin_headers(client):
    return _login(client, "admin", "AdminPass12345")


@pytest.fixture
def user_headers(client):
    client.post("/auth/register", json={"username": "alice", "email": "alice@example.com",
                                        "password": "AlicePass12345"})
    return _login(client, "alice", "AlicePass12345")


def register_person(client, headers, seed=1, name="Test Person One", consent=True):
    return client.post("/persons", headers=headers, data={
        "full_name": name, "age": "30", "last_known_location": "Synthetic City",
        "contact_info": "contact@example.com", "consent_confirmed": str(consent).lower()},
        files={"photo": ("p.jpg", synthetic_identity(seed), "image/jpeg")})
