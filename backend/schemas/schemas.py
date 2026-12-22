"""Pydantic request/response models. Embeddings are never part of any response."""
import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

DISCLAIMER = ("Similarity scores are NOT proof of identity or probabilities. "
              "Every candidate must be verified by an authorized human reviewer.")


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

    @field_validator("password")
    @classmethod
    def strong(cls, v: str) -> str:
        if not (re.search(r"[A-Za-z]", v) and re.search(r"\d", v)):
            raise ValueError("Password must contain letters and digits.")
        return v


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class UserAdminUpdate(BaseModel):
    role: str | None = Field(default=None, pattern="^(user|admin)$")
    is_active: bool | None = None


class PersonBase(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    age: int = Field(ge=0, le=120)
    gender: str | None = Field(default=None, max_length=30)
    last_known_location: str = Field(min_length=1, max_length=255)
    date_last_seen: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    contact_info: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)


class PersonUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = Field(default=None, max_length=30)
    last_known_location: str | None = Field(default=None, max_length=255)
    date_last_seen: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    contact_info: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(default=None, pattern="^(active|closed)$")


class PersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    age: int
    gender: str | None
    last_known_location: str
    date_last_seen: str | None
    contact_info: str | None  # hidden unless admin or record owner
    description: str | None
    status: str
    created_by: int
    created_at: datetime


class MatchOut(BaseModel):
    id: int
    rank: int
    similarity: float
    above_threshold: bool
    review_status: str
    review_note: str | None = None
    person: PersonOut | None


class SearchOut(BaseModel):
    reference: str
    status: str
    threshold_used: float
    warnings: list[str]
    created_at: datetime
    matches: list[MatchOut]
    disclaimer: str = DISCLAIMER


class SearchSummary(BaseModel):
    reference: str
    user_id: int
    status: str
    created_at: datetime
    match_count: int


class ReviewIn(BaseModel):
    review_status: str = Field(pattern="^(verified|rejected|needs_review)$")
    note: str | None = Field(default=None, max_length=1000)


class SettingsIn(BaseModel):
    review_threshold: float = Field(ge=0.0, le=1.0)


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int | None
    action: str
    detail: str | None
    created_at: datetime
