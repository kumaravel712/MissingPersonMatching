from tests.conftest import register_person, synthetic_identity


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_swagger_available(client):
    assert client.get("/docs").status_code == 200
    assert "/matching/search" in client.get("/openapi.json").json()["paths"]


def _make_match(client, user_headers):
    register_person(client, user_headers, seed=1)
    return client.post("/matching/search", headers=user_headers,
                       files={"photo": ("q.jpg", synthetic_identity(1), "image/jpeg")}).json()


def test_admin_verification_flow(client, user_headers, admin_headers):
    search = _make_match(client, user_headers)
    mid = search["matches"][0]["id"]
    assert client.patch(f"/admin/matches/{mid}", headers=user_headers, json={"review_status": "verified"}).status_code == 403
    assert client.patch(f"/admin/matches/{mid}", headers=admin_headers, json={"review_status": "bogus"}).status_code == 422
    r = client.patch(f"/admin/matches/{mid}", headers=admin_headers, json={"review_status": "needs_review", "note": "check ID"})
    assert r.status_code == 200 and r.json()["review_status"] == "needs_review"
    r = client.patch(f"/admin/matches/{mid}", headers=admin_headers, json={"review_status": "rejected"})
    assert r.json()["review_status"] == "rejected"
    pending = client.get("/admin/matches?review_status=rejected", headers=admin_headers).json()
    assert len(pending) == 1 and pending[0]["search_reference"] == search["reference"]
    assert client.patch("/admin/matches/9999", headers=admin_headers, json={"review_status": "verified"}).status_code == 404


def test_history_visibility_and_audit_log(client, user_headers, admin_headers):
    search = _make_match(client, user_headers)
    assert len(client.get("/matching/searches", headers=user_headers).json()) == 1
    assert client.get(f"/matching/searches/{search['reference']}", headers=user_headers).status_code == 200
    client.post("/auth/register", json={"username": "eve", "email": "eve@example.com", "password": "EvePassword123"})
    eve = {"Authorization": "Bearer " + client.post("/auth/login", json={"username": "eve", "password": "EvePassword123"}).json()["access_token"]}
    assert client.get("/matching/searches", headers=eve).json() == []
    assert client.get(f"/matching/searches/{search['reference']}", headers=eve).status_code == 404
    assert len(client.get("/matching/searches", headers=admin_headers).json()) == 1
    actions = {a["action"] for a in client.get("/admin/audit-logs", headers=admin_headers).json()}
    assert {"login", "search", "person_registered"} <= actions


def test_retention_purge(client, user_headers, admin_headers):
    _make_match(client, user_headers)
    assert client.post("/admin/retention/purge?days=30", headers=admin_headers).json()["deleted_searches"] == 0
    assert client.post("/admin/retention/purge?days=0", headers=user_headers).status_code == 403
    assert client.post("/admin/retention/purge?days=0", headers=admin_headers).json()["deleted_searches"] == 1
    assert client.get("/matching/searches", headers=admin_headers).json() == []


def test_deleting_person_keeps_history_but_hides_person(client, user_headers, admin_headers):
    search = _make_match(client, user_headers)
    pid = search["matches"][0]["person"]["id"]
    client.delete(f"/persons/{pid}", headers=admin_headers)
    again = client.get(f"/matching/searches/{search['reference']}", headers=admin_headers).json()
    assert again["matches"][0]["person"] is None


def test_openapi_has_no_embedding_fields(client):
    assert "vector" not in client.get("/openapi.json").text
