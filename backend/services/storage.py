"""Safe image storage: server-generated names, never user-supplied paths."""
import uuid
from pathlib import Path

from backend.config import get_settings


def save_image(data: bytes, extension: str) -> str:
    upload_dir = get_settings().upload_dir
    upload_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{extension}"
    (upload_dir / name).write_bytes(data)
    return name


def image_path(name: str) -> Path:
    base = get_settings().upload_dir.resolve()
    path = (base / name).resolve()
    if base not in path.parents:  # blocks path traversal
        raise ValueError("Invalid path")
    return path


def delete_image(name: str) -> None:
    try:
        image_path(name).unlink(missing_ok=True)
    except ValueError:
        pass
