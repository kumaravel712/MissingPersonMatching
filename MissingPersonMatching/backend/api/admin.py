from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.api.persons import person_out
from backend.config import get_settings
from backend.dependencies import require_admin
from backend.schemas.schemas import (AuditOut, MatchOut, ReviewIn, SettingsIn, UserAdminUpdate, UserOut)
from backend.services.audit import log_action
from backend.services.settings_service import get_threshold, set_threshold
from database.database import get_db
from database.models import AuditLog, MatchResult, SearchRecord, User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/matches", response_model=list[dict])
def list_matches(review_status: str | None = None, db: Session = Depends(get_db),
                 admin: User = Depends(require_admin)):
    """All candidate matches across searches, for the verification panel."""
    q = db.query(MatchResult)
    if review_status:
        q = q.filter(MatchResult.review_status == review_status)
    out = []
    for m in q.order_by(MatchResult.id.desc()).limit(300).all():
        item = MatchOut(id=m.id, rank=m.rank, similarity=round(m.similarity, 4),
                        above_threshold=m.above_threshold, review_status=m.review_status,
                        review_note=m.review_note,
                        person=person_out(m.person, admin) if m.person else None).model_dump(mode="json")
        item["search_reference"] = m.search.reference
        out.append(item)
    return out


@router.patch("/matches/{match_id}", response_model=MatchOut)
def review_match(match_id: int, body: ReviewIn, db: Session = Depends(get_db),
                 admin: User = Depends(require_admin)):
    """Human review step. Marking 'verified' records a reviewer decision, nothing automatic."""
    m = db.get(MatchResult, match_id)
    if not m:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Match not found.")
    m.review_status, m.review_note = body.review_status, body.note
    m.reviewed_by, m.reviewed_at = admin.id, datetime.now(timezone.utc)
    db.commit()
    log_action(db, admin.id, "match_reviewed", f"match={m.id} status={body.review_status}")
    return MatchOut(id=m.id, rank=m.rank, similarity=round(m.similarity, 4),
                    above_threshold=m.above_threshold, review_status=m.review_status,
                    review_note=m.review_note, person=person_out(m.person, admin) if m.person else None)


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return db.query(User).order_by(User.id).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: UserAdminUpdate, db: Session = Depends(get_db),
                admin: User = Depends(require_admin)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    if u.id == admin.id and (body.role == "user" or body.is_active is False):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot demote or deactivate yourself.")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(u, k, v)
    db.commit()
    log_action(db, admin.id, "user_updated", f"id={u.id} {body.model_dump(exclude_unset=True)}")
    return u


@router.get("/settings")
def read_settings(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return {"review_threshold": get_threshold(db), "search_retention_days": get_settings().search_retention_days}


@router.put("/settings")
def write_settings(body: SettingsIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    set_threshold(db, body.review_threshold)
    log_action(db, admin.id, "threshold_changed", str(body.review_threshold))
    return {"review_threshold": body.review_threshold}


@router.get("/audit-logs", response_model=list[AuditOut])
def audit_logs(limit: int = 200, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 1000)).all()


@router.post("/retention/purge")
def purge_old_searches(days: int | None = None, db: Session = Depends(get_db),
                       admin: User = Depends(require_admin)):
    """Delete search records (and their candidate lists) older than N days."""
    days = days if days is not None else get_settings().search_retention_days
    if days < 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "days must be >= 0")
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    old = db.query(SearchRecord).filter(SearchRecord.created_at < cutoff).all()
    for s in old:
        db.delete(s)
    db.commit()
    log_action(db, admin.id, "retention_purge", f"days={days} deleted={len(old)}")
    return {"deleted_searches": len(old)}
