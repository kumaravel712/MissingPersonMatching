from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.dependencies import get_current_user
from backend.schemas.schemas import LoginRequest, TokenOut, UserCreate, UserOut
from backend.services.audit import log_action
from backend.services.users import create_user
from backend.utils.security import create_access_token, verify_password
from database.database import get_db
from database.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: UserCreate, db: Session = Depends(get_db)):
    """Self-registration always creates a standard 'user'. Only admins can promote."""
    try:
        user = create_user(db, body.username, body.email, body.password)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Username or email already in use.")
    log_action(db, user.id, "user_registered", user.username)
    return user


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    # Same message for unknown user / wrong password (no account enumeration).
    if not user or not user.is_active or not verify_password(body.password, user.hashed_password):
        log_action(db, user.id if user else None, "login_failed", body.username[:50])
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid username or password.")
    log_action(db, user.id, "login", None)
    return TokenOut(access_token=create_access_token(user.id, user.role), role=user.role)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
