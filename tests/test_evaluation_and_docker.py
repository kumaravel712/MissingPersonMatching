"""Evaluation metrics (synthetic vectors) and Docker/Compose configuration checks."""
import os
import urllib.request
from pathlib import Path

import numpy as np
import pytest
import yaml

from scripts.evaluate import compute_metrics

ROOT = Path(__file__).resolve().parent.parent


def test_compute_metrics_known_answer():
    e = np.eye(4, dtype=np.float32)
    gallery = [("a", e[0]), ("b", e[1])]
    genuine = [("a", e[0]), ("b", e[0]), ("a", e[1])]   # 1 correct, 2 wrong
    impostors = [e[0], e[3]]                              # one matches 'a' perfectly
    m = compute_metrics(gallery, genuine, impostors, threshold=0.5, top_k=1)
    assert m["top1_rate"] == pytest.approx(1 / 3)
    assert m["false_match_rate"] == 0.5


def test_compose_file_is_consistent():
    c = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
    assert set(c["services"]) == {"backend", "frontend"}
    assert c["services"]["frontend"]["environment"]["API_URL"] == "http://backend:8000"
    assert c["services"]["frontend"]["depends_on"]["backend"]["condition"] == "service_healthy"
    for svc in c["services"].values():
        assert "healthcheck" in svc and svc["restart"] == "unless-stopped"
        assert (ROOT / svc["build"]["dockerfile"]).exists()
    mounts = " ".join(c["services"]["backend"]["volumes"])
    assert "/app/data" in mounts and "/app/uploads" in mounts
    assert set(c["volumes"]) >= {"mpm_data", "mpm_uploads"}


def test_no_secrets_in_docker_files():
    for name in ("docker-compose.yml", "Dockerfile.backend", "Dockerfile.frontend", ".env.example"):
        text = (ROOT / name).read_text()
        assert "SECRET_KEY=" not in text.replace("SECRET_KEY=\n", "") or name == "docker-compose.yml"
    assert "ADMIN_PASSWORD=\n" in (ROOT / ".env.example").read_text()


@pytest.mark.skipif(os.environ.get("RUN_DOCKER_TESTS") != "1", reason="Set RUN_DOCKER_TESTS=1 with the stack running.")
def test_running_docker_services_are_healthy():
    assert urllib.request.urlopen("http://localhost:8000/health", timeout=5).status == 200
    assert urllib.request.urlopen("http://localhost:8501/_stcore/health", timeout=5).status == 200
