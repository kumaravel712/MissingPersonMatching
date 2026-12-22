# Architecture

```mermaid
flowchart LR
  U[Browser<br/>Windows laptop] -->|HTTP 8501| F[Frontend container<br/>Streamlit]
  F -->|REST + JWT<br/>http://backend:8000| B[Backend container<br/>FastAPI]
  U -->|Swagger /docs 8000| B
  B --> AI[ai_engine<br/>YuNet + SFace + cosine]
  B --> DB[(SQLite<br/>volume mpm_data)]
  B --> IMG[(Photos<br/>volume mpm_uploads)]
  B --> M[(AI models<br/>volume mpm_models)]
```

## Search pipeline
upload -> validate (type, size, real image content, re-encode) -> detect faces -> pick largest face (warn if several) -> quality warnings (small, blurry) -> embedding (128 numbers) -> cosine similarity vs stored embeddings of **active** records -> top 5 -> store ranked candidates (status `pending`) -> **admin review** (verified / rejected / needs_review).

The query photo is processed in memory and never written to disk.

## Folder layout and why
`ai_engine/` and `database/` sit at the project root and are copied into the backend image next to `backend/`, so imports such as `from ai_engine.similarity import ...` work identically on Windows and in Docker.

## Database tables
`users`, `missing_persons`, `face_embeddings` (FK -> person, cascade delete), `searches`, `match_results` (FK -> search, FK -> person, SET NULL on delete), `audit_logs`, `app_settings`. Switch to PostgreSQL by changing `DATABASE_URL` and adding `psycopg[binary]` to `requirements-backend.txt` (add Alembic migrations before real use).

## Security decisions
- Passwords hashed with scrypt (salted). JWT bearer tokens (60 min by default).
- Roles: `user`, `admin`. Self-registration always gives `user`.
- Contact details visible only to admins and the record's creator.
- Embeddings are never in any API response. Photos only via authenticated `/persons/{id}/photo`.
- Uploaded images are re-encoded (strips EXIF/GPS) and saved under random names.
- Audit log for logins, searches, registrations, reviews, deletions, setting changes.
