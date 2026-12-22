import numpy as np

from ai_engine.similarity import cosine_similarity, from_bytes, rank_candidates, to_bytes
from tests.conftest import FakeDetector, blank_image, register_person, synthetic_identity


def test_cosine_similarity_basics():
    a = np.array([1.0, 0.0])
    assert cosine_similarity(a, a) == 1.0
    assert abs(cosine_similarity(a, np.array([0.0, 1.0]))) < 1e-9
    assert cosine_similarity(a, -a) == -1.0
    assert cosine_similarity(a, np.zeros(2)) == 0.0


def test_embedding_bytes_roundtrip():
    v = np.random.rand(128).astype(np.float32)
    assert np.allclose(from_bytes(to_bytes(v)), v)


def test_ranking_orders_and_dedupes_people():
    q = np.array([1.0, 0.0])
    gallery = [(1, np.array([0.0, 1.0])), (2, np.array([0.9, 0.1])), (2, np.array([0.1, 0.9])), (3, np.array([1.0, 0.0]))]
    ranked = rank_candidates(q, gallery, top_k=2)
    assert [pid for pid, _ in ranked] == [3, 2]


def _search(client, headers, data):
    return client.post("/matching/search", headers=headers, files={"photo": ("q.jpg", data, "image/jpeg")})


def test_search_ranks_true_person_first_and_has_disclaimer(client, user_headers):
    for seed in (1, 2, 3):
        register_person(client, user_headers, seed=seed, name=f"Synthetic {seed}")
    r = _search(client, user_headers, synthetic_identity(2, noise=0.02))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["matches"][0]["person"]["full_name"] == "Synthetic 2"
    assert body["matches"][0]["rank"] == 1 and body["matches"][0]["above_threshold"] is True
    assert "NOT proof" in body["disclaimer"]
    assert body["matches"][0]["review_status"] == "pending"
    assert [m["similarity"] for m in body["matches"]] == sorted((m["similarity"] for m in body["matches"]), reverse=True)


def test_search_returns_at_most_top5(client, user_headers):
    for seed in range(1, 8):
        register_person(client, user_headers, seed=seed, name=f"P{seed}")
    assert len(_search(client, user_headers, synthetic_identity(1)).json()["matches"]) == 5


def test_search_no_candidates_when_empty(client, user_headers):
    body = _search(client, user_headers, synthetic_identity(1)).json()
    assert body["status"] == "no_candidates" and body["matches"] == []


def test_search_no_face(client, user_headers):
    r = client.post("/matching/search", headers=user_headers, files={"photo": ("q.png", blank_image(), "image/png")})
    assert r.status_code == 200 and r.json()["status"] == "no_face"


def test_search_multiple_faces_warns(client, user_headers):
    register_person(client, user_headers, seed=1)
    FakeDetector.faces_to_return = 3
    body = _search(client, user_headers, synthetic_identity(1)).json()
    assert any("3 faces" in w for w in body["warnings"])


def test_search_invalid_file_and_auth(client, user_headers):
    assert _search(client, user_headers, b"junk").status_code == 400
    assert client.post("/matching/search", files={"photo": ("q.jpg", synthetic_identity(1), "image/jpeg")}).status_code == 401


def test_search_photo_is_not_stored(client, user_headers):
    from backend.config import get_settings
    register_person(client, user_headers, seed=1)
    before = len(list(get_settings().upload_dir.iterdir()))
    _search(client, user_headers, synthetic_identity(1))
    assert len(list(get_settings().upload_dir.iterdir())) == before


def test_threshold_configurable_by_admin(client, user_headers, admin_headers):
    register_person(client, user_headers, seed=1)
    assert client.put("/admin/settings", headers=user_headers, json={"review_threshold": 0.9}).status_code == 403
    client.put("/admin/settings", headers=admin_headers, json={"review_threshold": 0.999999})
    body = _search(client, user_headers, synthetic_identity(1, noise=0.05)).json()
    assert body["threshold_used"] == 0.999999 and body["matches"][0]["above_threshold"] is False
    assert client.put("/admin/settings", headers=admin_headers, json={"review_threshold": 5}).status_code == 422
