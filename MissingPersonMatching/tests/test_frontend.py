"""Frontend tests: the Streamlit client talks to the real FastAPI app (in-process, fake AI models)."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend.main import app
from tests.conftest import register_person, synthetic_identity

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
sys.path.insert(0, str(FRONTEND))
from components import api  # noqa: E402


@pytest.fixture(autouse=True)
def route_requests_to_app(monkeypatch):
    """Make components.api.requests.request call the FastAPI app directly."""
    with TestClient(app) as tc:
        def fake_request(method, url, headers=None, timeout=None, **kw):
            return tc.request(method, url.replace(api.API_URL, ""), headers=headers, **kw)
        monkeypatch.setattr(api.requests, "request", fake_request)
        yield tc


def test_api_client_full_flow(route_requests_to_app):
    assert api.health()
    api.register_user("dana", "dana@example.com", "DanaPassword123")
    tok = api.login("dana", "DanaPassword123")["access_token"]
    assert api.me(tok)["username"] == "dana"
    rec = api.register_person(tok, {"full_name": "Synthetic A", "age": 22, "last_known_location": "Town",
                                    "contact_info": "x@example.com", "consent_confirmed": "true"},
                              "a.jpg", synthetic_identity(11), "image/jpeg")
    assert api.get_person(tok, rec["id"])["full_name"] == "Synthetic A"
    assert api.person_photo(tok, rec["id"])[:2] == b"\xff\xd8"
    res = api.search(tok, "q.jpg", synthetic_identity(11, noise=0.02), "image/jpeg")
    assert res["matches"][0]["person"]["id"] == rec["id"]
    assert api.get_search(tok, res["reference"])["reference"] == res["reference"]
    assert len(api.list_searches(tok)) == 1


def test_api_client_errors_are_readable():
    with pytest.raises(api.ApiError, match="Invalid username or password"):
        api.login("nobody", "wrong")
    with pytest.raises(api.ApiError):
        api.register_user("x", "bad-email", "short")


def test_admin_functions_via_client():
    tok = api.login("admin", "AdminPass12345")["access_token"]
    assert api.set_threshold(tok, 0.5)["review_threshold"] == 0.5
    assert api.get_settings(tok)["review_threshold"] == 0.5
    assert len(api.admin_users(tok)) >= 1
    assert isinstance(api.audit_logs(tok), list)
    assert api.purge(tok, 30)["deleted_searches"] == 0


PAGES = sorted(p.name for p in (FRONTEND / "pages").glob("*.py"))


@pytest.mark.parametrize("page", PAGES)
def test_pages_stop_when_logged_out(page):
    at = AppTest.from_file(str(FRONTEND / "pages" / page), default_timeout=30).run()
    assert not at.exception
    assert any("log in" in w.value.lower() for w in at.warning)


@pytest.mark.parametrize("page", PAGES)
def test_pages_render_for_admin(page, route_requests_to_app):
    tok = api.login("admin", "AdminPass12345")["access_token"]
    # give the pages some data to show
    client = route_requests_to_app
    headers = {"Authorization": f"Bearer {tok}"}
    register_person(client, headers, seed=3)
    at = AppTest.from_file(str(FRONTEND / "pages" / page), default_timeout=30)
    at.session_state["token"], at.session_state["role"], at.session_state["username"] = tok, "admin", "admin"
    at.session_state["last_search"] = api.search(tok, "q.jpg", synthetic_identity(3), "image/jpeg")
    at.run()
    assert not at.exception, at.exception


def test_admin_pages_blocked_for_standard_user():
    api.register_user("erin", "erin@example.com", "ErinPassword123")
    tok = api.login("erin", "ErinPassword123")["access_token"]
    for page in ("7_Admin_Verification.py", "8_User_Management.py"):
        at = AppTest.from_file(str(FRONTEND / "pages" / page), default_timeout=30)
        at.session_state["token"], at.session_state["role"], at.session_state["username"] = tok, "user", "erin"
        at.run()
        assert any("Administrator access required" in e.value for e in at.error)


def test_login_page_logs_in():
    at = AppTest.from_file(str(FRONTEND / "app.py"), default_timeout=30).run()
    assert not at.exception
    at.text_input[0].set_value("admin"); at.text_input[1].set_value("AdminPass12345")
    at.button[0].click().run()
    assert at.session_state["role"] == "admin"
