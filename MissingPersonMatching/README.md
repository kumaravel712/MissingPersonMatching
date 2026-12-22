# Missing Person Matching
**An AI-Powered Facial Recognition and Person Identification System, an educational prototype.**

> ⚠️ Similarity scores are **not proof of identity** and not probabilities. Every candidate must be verified by an authorized human. This is **not** a production or law-enforcement system. Do not use real missing-person data without legal authorization, privacy review and a security audit.

## 1. Overview
A web app where authorized users register missing-person records (with a photo) and search by photo. The app returns up to 5 *possible* candidates ranked by cosine similarity; administrators review and mark each as verified, rejected, or needing further review.

## 2. Problem statement
Manually comparing photos against many records is slow. This prototype shows how face embeddings can shortlist candidates for a human to check.

## 3. Objectives
Register records, validate uploads, detect faces, create embeddings, rank by cosine similarity, enforce roles, keep an audit trail, and run on any Windows laptop (CPU only) via Docker.

## 4. Technologies
Python 3.11, FastAPI, Pydantic, SQLAlchemy + SQLite, Streamlit, OpenCV, NumPy, YuNet (MIT) + SFace (Apache-2.0) models, PyJWT, scrypt password hashing, pytest, Docker Compose.

## 5. Architecture
See [docs/architecture.md](docs/architecture.md) (Mermaid diagram):

```mermaid
flowchart LR
  U[Browser] --> F[Streamlit :8501] --> B[FastAPI :8000]
  B --> AI[YuNet + SFace + cosine]
  B --> DB[(SQLite volume)]
  B --> IMG[(Photos volume)]
```

## 6. Folder structure
```
MissingPersonMatching/
├── backend/        main.py config.py dependencies.py api/ schemas/ services/ utils/
├── frontend/       app.py (login) pages/ components/
├── ai_engine/      preprocessing, face_detection, face_embedding, similarity, face_matching, model_loader
├── database/       database.py models.py init_db.py migrations/
├── scripts/        download_models.py create_admin.py evaluate.py make_synthetic_data.py start_backend.py
├── tests/  docs/  uploads/  models/  data/
├── Dockerfile.backend  Dockerfile.frontend  docker-compose.yml
├── .env.example  .dockerignore  .gitignore  requirements*.txt  LICENSE
```
`ai_engine/` and `database/` are at the root and copied into the backend image, so imports work the same locally and in Docker.

## 7. Features
Login/logout, roles (user/admin), person registration with consent checkbox, secure image validation, face detection with no-face / multi-face / blur / small-face handling, replaceable embedding interface, top-5 ranking, configurable review threshold, admin verification, history, audit log, user management, retention purge, private photo serving.

## 8. Prerequisites (Windows 10/11, Intel or AMD, no GPU needed)
Minimum 8 GB RAM, 15 GB free disk, virtualization enabled in BIOS. Recommended 16 GB RAM. Software: Docker Desktop (WSL 2), Git. Python on Windows is **not** required.

## 9. Install Docker Desktop
In PowerShell as Administrator: `wsl --install` (restart if asked). Install Docker Desktop from docker.com (WSL 2 backend), open it, wait for "Engine running". Check:
```powershell
docker --version
docker compose version
docker run hello-world
```

## 10. Project installation
```powershell
git clone <your-repo-url> MissingPersonMatching
cd MissingPersonMatching
```
(or unzip the ZIP and open PowerShell in that folder.)

## 11. Environment configuration
```powershell
Copy-Item .env.example .env
docker run --rm python:3.11-slim python -c "import secrets; print(secrets.token_hex(32))"
notepad .env
```
Paste the generated text after `SECRET_KEY=`, choose `ADMIN_PASSWORD` (10+ characters). Save. Never commit `.env`.

## 12. Database setup
Automatic. Tables are created at backend start-up, and the first admin is created from `ADMIN_*`. SQLite lives in the Docker volume `mpm_data`.

## 13. AI model setup
At start-up the backend downloads **YuNet** (MIT) and **SFace** (Apache-2.0) from OpenCV Zoo into volume `mpm_models` and verifies SHA-256 hashes. Needs internet on first start only. To retry: `docker compose restart backend`. Manual: `docker compose exec backend python scripts/download_models.py`. Until the models exist, registration and search return a clear 503 message. If hash verification fails, the file is rejected (see `ALLOW_UNVERIFIED_MODELS` in `.env.example`; only use it if you verified the files yourself). The hashes in `scripts/download_models.py` came from a third-party mirror's listing and were **not** checked by me against the official files. Confirm them against OpenCV Zoo (the official repository) before relying on them.
Licenses: YuNet MIT, SFace Apache-2.0 (per OpenCV Zoo; re-check the model cards yourself).

## 14. Run
```powershell
docker compose up --build
```
First build takes several minutes. Stop (data kept): `docker compose down`. Reset everything including data: `docker compose down -v`.
Other commands: `docker compose logs -f backend`, `docker compose restart backend`, `docker compose ps`.

## 15. URLs
- Frontend: http://localhost:8501
- API docs (Swagger): http://localhost:8000/docs
- Health: http://localhost:8000/health

Ports are bound to `127.0.0.1` (this computer only).

## 16. API
See [docs/api_documentation.md](docs/api_documentation.md).

## 17. Tests
```powershell
docker compose run --rm --no-deps -v ${PWD}:/src -w /src backend sh -c "pip install -q -r requirements-dev.txt && python -m pytest -q"
```
Or without Docker: `python -m venv .venv; .venv\Scripts\activate; pip install -r requirements-dev.txt; python -m pytest -q`.
Docker health test: with the stack running, `$env:RUN_DOCKER_TESTS="1"; python -m pytest tests/test_evaluation_and_docker.py`.
Results in this repo: [docs/testing_report.md](docs/testing_report.md).

## 18. Troubleshooting
| Problem | Fix |
|---|---|
| `SECRET_KEY` error on `up` | Fill `SECRET_KEY` in `.env` |
| "Docker daemon not running" | Open Docker Desktop, wait for Engine running |
| WSL 2 error | `wsl --update`, restart |
| Virtualization disabled | Enable in BIOS |
| Port 8000/8501 in use | `netstat -ano \| findstr :8501`, stop that app or change the left side of `ports:` |
| Cannot log in as admin | Admin is only created if `ADMIN_*` are set; check `docker compose logs backend` |
| "Face model not found" (503) | Models not downloaded; check internet, then `docker compose restart backend` |
| No face detected | Use a clear, front-facing, well-lit photo |
| Build fails on `pip install` | Check internet; retry `docker compose build --no-cache` |
| Data lost | You used `down -v`; plain `down` keeps it |

## 19. Limitations
- Not validated for real-world use; no accuracy figure is claimed. Measure with `scripts/evaluate.py` on consented data.
- Face matching has uneven error rates across demographics and photo conditions.
- No liveness or age-progression handling; children's faces change over time.
- Embeddings are stored unencrypted in SQLite (use disk encryption / a managed DB with encryption for anything real).
- Login has no rate limiting or lockout yet. Tokens cannot be revoked before expiry.
- SQLite and local file storage suit one machine only.
- The Docker setup and live model download were **not** run in my build environment; run the verification steps below on your laptop.

## 20. Future enhancements
PostgreSQL + Alembic, rate limiting, 2FA, embedding encryption, liveness checks, vector index for large galleries, multi-photo enrollment UI, HTTPS reverse proxy.

---
## Verify on your laptop (checklist)
1. `docker compose up --build` shows both services **healthy** (`docker compose ps`).
2. Open http://localhost:8501, log in as admin.
3. `docker compose logs backend` shows both models `[ok]`.
4. Register a record with a **consented** photo, then search with a different photo of the same person.
5. `docker compose down` then `up` again: the record is still there.

## Deployment notes
Push to GitHub (`.env`, uploads and data are git-ignored). Free tiers change and have limits (sleeping apps, small disks, no persistent volumes on some), so check each provider's current terms. Anything public needs HTTPS (reverse proxy such as Caddy or the host's TLS), secrets in the host's secret store, a real database (PostgreSQL), object storage for photos, backups, rate limiting, and a legal/privacy review. Do not deploy real biometric data from this prototype.

### Production security checklist
- [ ] Strong random `SECRET_KEY`, unique admin password, `.env` never committed
- [ ] HTTPS only; backend not publicly exposed except via the proxy
- [ ] PostgreSQL + encrypted storage and backups; photos in private object storage
- [ ] Rate limiting / lockout / 2FA for logins
- [ ] Retention schedule enforced; deletion procedure documented
- [ ] Legal authorization, consent records, privacy impact assessment
- [ ] Independent security review and measured fairness/accuracy evaluation
