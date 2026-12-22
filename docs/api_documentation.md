# API reference
Interactive docs (Swagger UI): http://localhost:8000/docs . All endpoints except `/health`, `/auth/register`, `/auth/login` need `Authorization: Bearer <token>`.

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | /health | public | Health check |
| POST | /auth/register | public | Create standard user |
| POST | /auth/login | public | Get token |
| GET | /auth/me | user | Profile |
| POST | /persons | user | Register person (multipart form + photo + `consent_confirmed`) |
| GET | /persons | user | List records |
| GET | /persons/{id} | user | One record |
| PUT | /persons/{id} | owner/admin | Update |
| DELETE | /persons/{id} | admin | Delete record, photo, embeddings |
| GET | /persons/{id}/photo | user | Photo (private) |
| POST | /matching/search | user | Upload photo, get ranked candidates |
| GET | /matching/searches | user (own) / admin (all) | History |
| GET | /matching/searches/{ref} | owner/admin | One search |
| GET | /admin/matches | admin | Candidates for review (`?review_status=`) |
| PATCH | /admin/matches/{id} | admin | Review: verified / rejected / needs_review |
| GET/PATCH | /admin/users, /admin/users/{id} | admin | Manage roles / activation |
| GET/PUT | /admin/settings | admin | Review threshold |
| GET | /admin/audit-logs | admin | Audit log |
| POST | /admin/retention/purge?days=N | admin | Delete old searches |

Status codes: 200/201/204 success; 400 invalid image; 401 not logged in; 403 not allowed; 404 not found; 409 duplicate user; 422 validation / no face / consent missing; 503 AI models not downloaded.
