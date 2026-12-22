"""Application settings, read from environment variables (see .env.example)."""
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # project root, works on any OS/drive
PLACEHOLDER_SECRET = "CHANGE_ME"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    secret_key: str = PLACEHOLDER_SECRET
    access_token_minutes: int = 60

    database_url: str = f"sqlite:///{(BASE_DIR / 'data' / 'app.db').as_posix()}"
    upload_dir: Path = BASE_DIR / "uploads"
    model_dir: Path = BASE_DIR / "models"

    max_upload_mb: int = 5
    min_face_px: int = 80          # smallest accepted face (pixels, shorter side)
    blur_threshold: float = 60.0   # Laplacian variance below this = "blurry" warning

    default_review_threshold: float = 0.363  # OpenCV's published SFace cosine threshold
    top_k: int = 5
    search_retention_days: int = 30

    # Optional first admin, created at startup if it does not exist.
    admin_username: str = ""
    admin_email: str = ""
    admin_password: str = ""

    allow_unverified_models: bool = False

    @field_validator("secret_key")
    @classmethod
    def _check_secret(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters. See .env.example.")
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
