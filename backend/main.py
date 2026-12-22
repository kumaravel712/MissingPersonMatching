"""FastAPI entry point. Swagger UI: /docs"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from backend.api import admin, auth, matching, persons
from backend.config import get_settings
from backend.services.users import ensure_admin
from database import models  # noqa: F401
from database.database import SessionLocal
from database.init_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    init_db()
    s.upload_dir.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        ensure_admin(db, s.admin_username, s.admin_email, s.admin_password)
    yield


app = FastAPI(
    title="Missing Person Matching API",
    description="Educational prototype. Similarity scores are NOT proof of identity; "
                "every candidate requires verification by an authorized human reviewer.",
    version="1.0.0", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(persons.router)
app.include_router(matching.router)
app.include_router(admin.router)


@app.get("/health", tags=["health"])
def health():
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok"}
