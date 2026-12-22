"""Thin client for the FastAPI backend. Every page uses these functions."""
import os

import requests

API_URL = os.environ.get("API_URL", "http://localhost:8000").rstrip("/")
TIMEOUT = 60


class ApiError(Exception):
    """Readable error to show in the UI."""


def _message(resp: requests.Response) -> str:
    try:
        detail = resp.json().get("detail", resp.text)
    except ValueError:
        return f"Server error ({resp.status_code})."
    if isinstance(detail, list):  # pydantic validation errors
        return "; ".join(f"{'.'.join(str(x) for x in d.get('loc', [])[1:])}: {d.get('msg')}" for d in detail)
    return str(detail)


def _request(method: str, path: str, token: str | None = None, **kwargs):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        resp = requests.request(method, API_URL + path, headers=headers, timeout=TIMEOUT, **kwargs)
    except requests.RequestException:
        raise ApiError("Cannot reach the backend service. Is it running?")
    if resp.status_code >= 400:
        raise ApiError(_message(resp))
    return resp


def health() -> bool:
    try:
        return _request("GET", "/health").json().get("status") == "ok"
    except ApiError:
        return False


def login(username: str, password: str) -> dict:
    return _request("POST", "/auth/login", json={"username": username, "password": password}).json()


def register_user(username: str, email: str, password: str) -> dict:
    return _request("POST", "/auth/register", json={"username": username, "email": email, "password": password}).json()


def me(token): return _request("GET", "/auth/me", token).json()


def register_person(token, fields: dict, photo_name: str, photo_bytes: bytes, mime: str) -> dict:
    return _request("POST", "/persons", token, data=fields, files={"photo": (photo_name, photo_bytes, mime)}).json()


def list_persons(token, limit=200): return _request("GET", f"/persons?limit={limit}", token).json()
def get_person(token, pid): return _request("GET", f"/persons/{pid}", token).json()
def update_person(token, pid, body): return _request("PUT", f"/persons/{pid}", token, json=body).json()
def delete_person(token, pid): _request("DELETE", f"/persons/{pid}", token)
def person_photo(token, pid) -> bytes: return _request("GET", f"/persons/{pid}/photo", token).content


def search(token, photo_name, photo_bytes, mime) -> dict:
    return _request("POST", "/matching/search", token, files={"photo": (photo_name, photo_bytes, mime)}).json()


def list_searches(token): return _request("GET", "/matching/searches", token).json()
def get_search(token, ref): return _request("GET", f"/matching/searches/{ref}", token).json()


def admin_matches(token, review_status=None):
    path = "/admin/matches" + (f"?review_status={review_status}" if review_status else "")
    return _request("GET", path, token).json()


def review_match(token, match_id, status, note): return _request("PATCH", f"/admin/matches/{match_id}", token, json={"review_status": status, "note": note}).json()
def admin_users(token): return _request("GET", "/admin/users", token).json()
def update_user(token, uid, body): return _request("PATCH", f"/admin/users/{uid}", token, json=body).json()
def get_settings(token): return _request("GET", "/admin/settings", token).json()
def set_threshold(token, value): return _request("PUT", "/admin/settings", token, json={"review_threshold": value}).json()
def audit_logs(token): return _request("GET", "/admin/audit-logs", token).json()
def purge(token, days): return _request("POST", f"/admin/retention/purge?days={days}", token).json()
