from tests.conftest import FakeDetector, blank_image, register_person, synthetic_identity


def test_register_person_success(client, user_headers):
    r = register_person(client, user_headers)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["full_name"] == "Test Person One"
    assert "embedding" not in r.text and "vector" not in r.text and "image_path" not in r.text


def test_consent_required(client, user_headers):
    assert register_person(client, user_headers, consent=False).status_code == 422


def test_invalid_age_rejected(client, user_headers):
    r = client.post("/persons", headers=user_headers, data={
        "full_name": "X", "age": "500", "last_known_location": "Y", "contact_info": "z",
        "consent_confirmed": "true"}, files={"photo": ("p.jpg", synthetic_identity(1), "image/jpeg")})
    assert r.status_code == 422


def test_image_validation(client, user_headers):
    def post(data, name="p.jpg"):
        return client.post("/persons", headers=user_headers, data={
            "full_name": "X", "age": "20", "last_known_location": "Y", "contact_info": "z",
            "consent_confirmed": "true"}, files={"photo": (name, data, "image/jpeg")})
    assert post(b"").status_code == 400                           # empty
    assert post(b"not an image at all").status_code == 400        # not an image
    assert post(b"GIF89a" + b"\x00" * 50, "x.jpg").status_code == 400  # wrong/invalid format
    assert post(b"\xff" * (6 * 1024 * 1024)).status_code == 400   # too large (>5MB)


def test_no_face_rejected_at_registration(client, user_headers):
    r = client.post("/persons", headers=user_headers, data={
        "full_name": "X", "age": "20", "last_known_location": "Y", "contact_info": "z",
        "consent_confirmed": "true"}, files={"photo": ("p.png", blank_image(), "image/png")})
    assert r.status_code == 422 and "No face" in r.text


def test_list_get_and_contact_privacy(client, user_headers, admin_headers):
    pid = register_person(client, admin_headers, seed=5, name="Admin Record").json()["id"]
    as_user = client.get(f"/persons/{pid}", headers=user_headers).json()
    assert as_user["contact_info"] is None                       # hidden from non-owner users
    assert client.get(f"/persons/{pid}", headers=admin_headers).json()["contact_info"]
    assert len(client.get("/persons", headers=user_headers).json()) == 1
    assert client.get("/persons/9999", headers=user_headers).status_code == 404


def test_update_permissions(client, user_headers, admin_headers):
    pid = register_person(client, admin_headers, seed=5).json()["id"]
    assert client.put(f"/persons/{pid}", headers=user_headers, json={"age": 31}).status_code == 403
    r = client.put(f"/persons/{pid}", headers=admin_headers, json={"age": 31})
    assert r.status_code == 200 and r.json()["age"] == 31


def test_delete_requires_admin_and_removes_data(client, user_headers, admin_headers):
    pid = register_person(client, user_headers, seed=7).json()["id"]
    assert client.delete(f"/persons/{pid}", headers=user_headers).status_code == 403
    assert client.get(f"/persons/{pid}/photo", headers=user_headers).status_code == 200
    assert client.delete(f"/persons/{pid}", headers=admin_headers).status_code == 204
    assert client.get(f"/persons/{pid}", headers=admin_headers).status_code == 404


def test_photo_requires_auth(client, user_headers):
    pid = register_person(client, user_headers).json()["id"]
    assert client.get(f"/persons/{pid}/photo").status_code == 401


def test_multiple_faces_still_registers_with_nothing_unsafe(client, user_headers):
    FakeDetector.faces_to_return = 2
    assert register_person(client, user_headers).status_code == 201
