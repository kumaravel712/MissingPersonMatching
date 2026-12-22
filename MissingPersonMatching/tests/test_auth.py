from backend.utils.security import hash_password, verify_password
from database.database import SessionLocal, engine
from sqlalchemy import text


def test_database_connection():
    with engine.connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar() == 1


def test_password_hash_and_verify():
    h = hash_password("Secret12345")
    assert "Secret12345" not in h
    assert verify_password("Secret12345", h)
    assert not verify_password("wrong", h)


def test_register_and_login(client):
    r = client.post("/auth/register", json={"username": "bob", "email": "bob@example.com",
                                            "password": "BobPassword123"})
    assert r.status_code == 201 and r.json()["role"] == "user"
    assert "password" not in r.text
    ok = client.post("/auth/login", json={"username": "bob", "password": "BobPassword123"})
    assert ok.status_code == 200 and ok.json()["access_token"]
    bad = client.post("/auth/login", json={"username": "bob", "password": "nope"})
    assert bad.status_code == 401


def test_duplicate_and_weak_password(client):
    body = {"username": "bob", "email": "bob@example.com", "password": "BobPassword123"}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409
    weak = {"username": "carl", "email": "c@example.com", "password": "short"}
    assert client.post("/auth/register", json=weak).status_code == 422


def test_protected_endpoint_needs_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/persons").status_code == 401
    assert client.get("/persons", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_me(client, user_headers):
    assert client.get("/auth/me", headers=user_headers).json()["username"] == "alice"


def test_role_based_access(client, user_headers, admin_headers):
    assert client.get("/admin/users", headers=user_headers).status_code == 403
    assert client.get("/admin/audit-logs", headers=user_headers).status_code == 403
    assert client.get("/admin/users", headers=admin_headers).status_code == 200


def test_admin_can_change_roles_not_self_demote(client, user_headers, admin_headers):
    users = client.get("/admin/users", headers=admin_headers).json()
    alice = next(u for u in users if u["username"] == "alice")
    admin = next(u for u in users if u["username"] == "admin")
    r = client.patch(f"/admin/users/{alice['id']}", headers=admin_headers, json={"role": "admin"})
    assert r.json()["role"] == "admin"
    assert client.patch(f"/admin/users/{admin['id']}", headers=admin_headers, json={"role": "user"}).status_code == 400


def test_deactivated_user_cannot_use_token(client, user_headers, admin_headers):
    users = client.get("/admin/users", headers=admin_headers).json()
    alice = next(u for u in users if u["username"] == "alice")
    client.patch(f"/admin/users/{alice['id']}", headers=admin_headers, json={"is_active": False})
    assert client.get("/auth/me", headers=user_headers).status_code == 401
