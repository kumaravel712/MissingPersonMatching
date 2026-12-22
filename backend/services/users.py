from sqlalchemy.orm import Session

from backend.utils.security import hash_password
from database.models import User


def create_user(db: Session, username: str, email: str, password: str, role: str = "user") -> User:
    user = User(username=username, email=email.lower(), hashed_password=hash_password(password), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def ensure_admin(db: Session, username: str, email: str, password: str) -> bool:
    """Create the bootstrap admin from env vars if missing. Returns True if created."""
    if not (username and email and password):
        return False
    if db.query(User).filter(User.username == username).first():
        return False
    create_user(db, username, email, password, role="admin")
    return True
