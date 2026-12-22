from sqlalchemy.orm import Session

from backend.config import get_settings
from database.models import AppSetting


def get_threshold(db: Session) -> float:
    row = db.get(AppSetting, "review_threshold")
    return float(row.value) if row else get_settings().default_review_threshold


def set_threshold(db: Session, value: float) -> None:
    row = db.get(AppSetting, "review_threshold")
    if row:
        row.value = str(value)
    else:
        db.add(AppSetting(key="review_threshold", value=str(value)))
    db.commit()
