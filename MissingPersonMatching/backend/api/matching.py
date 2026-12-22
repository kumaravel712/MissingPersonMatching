import json
import secrets

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ai_engine.face_matching import NoFaceError, extract_embedding
from ai_engine.model_loader import ModelsUnavailableError, get_detector, get_embedder
from ai_engine.preprocessing import ImageValidationError, validate_image
from ai_engine.similarity import from_bytes, rank_candidates
from backend.api.persons import person_out
from backend.config import get_settings
from backend.dependencies import get_current_user
from backend.schemas.schemas import MatchOut, SearchOut, SearchSummary
from backend.services.audit import log_action
from backend.services.settings_service import get_threshold
from database.database import get_db
from database.models import FaceEmbedding, MatchResult, MissingPerson, SearchRecord, User

router = APIRouter(prefix="/matching", tags=["matching"])


def search_out(s: SearchRecord, viewer: User) -> SearchOut:
    matches = [MatchOut(id=m.id, rank=m.rank, similarity=round(m.similarity, 4),
                        above_threshold=m.above_threshold, review_status=m.review_status,
                        review_note=m.review_note,
                        person=person_out(m.person, viewer) if m.person else None)
               for m in sorted(s.matches, key=lambda m: m.rank)]
    return SearchOut(reference=s.reference, status=s.status, threshold_used=s.threshold_used,
                     warnings=json.loads(s.warnings or "[]"), created_at=s.created_at, matches=matches)


@router.post("/search", response_model=SearchOut)
async def search(photo: UploadFile = File(...), db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    """The query photo is processed in memory and is NOT saved to disk."""
    s = get_settings()
    threshold = get_threshold(db)
    record = SearchRecord(reference="S-" + secrets.token_hex(4).upper(), user_id=user.id,
                          status="completed", threshold_used=threshold)
    try:
        img = validate_image(await photo.read(), s.max_upload_mb * 1024 * 1024)
        detector, embedder = get_detector(), get_embedder()
        result = extract_embedding(img, detector, embedder, s.min_face_px, s.blur_threshold)
    except ImageValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except ModelsUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    except NoFaceError as exc:
        record.status = "no_face"
        record.warnings = json.dumps([str(exc)])
        db.add(record)
        db.commit()
        log_action(db, user.id, "search", f"{record.reference} no_face")
        return search_out(record, user)

    # Only embeddings from the same model, and only for active records.
    rows = (db.query(FaceEmbedding.person_id, FaceEmbedding.vector)
            .join(MissingPerson).filter(MissingPerson.status == "active",
                                        FaceEmbedding.model_id == embedder.model_id).all())
    gallery = [(pid, from_bytes(vec)) for pid, vec in rows]
    ranked = rank_candidates(result.embedding, gallery, s.top_k)
    record.warnings = json.dumps(result.warnings)
    if not ranked:
        record.status = "no_candidates"
    db.add(record)
    db.flush()
    for rank, (pid, score) in enumerate(ranked, start=1):
        db.add(MatchResult(search_id=record.id, person_id=pid, rank=rank, similarity=score,
                           above_threshold=score >= threshold))
    db.commit()
    db.refresh(record)
    log_action(db, user.id, "search", f"{record.reference} candidates={len(ranked)}")
    return search_out(record, user)


@router.get("/searches", response_model=list[SearchSummary])
def list_searches(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(SearchRecord, func.count(MatchResult.id)).outerjoin(MatchResult)
    if user.role != "admin":
        q = q.filter(SearchRecord.user_id == user.id)
    rows = q.group_by(SearchRecord.id).order_by(SearchRecord.id.desc()).limit(200).all()
    return [SearchSummary(reference=s.reference, user_id=s.user_id, status=s.status,
                          created_at=s.created_at, match_count=n) for s, n in rows]


@router.get("/searches/{reference}", response_model=SearchOut)
def get_search(reference: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.query(SearchRecord).filter(SearchRecord.reference == reference).first()
    if not s or (user.role != "admin" and s.user_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Search not found.")
    return search_out(s, user)
