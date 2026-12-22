from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from ai_engine.face_matching import NoFaceError, extract_embedding
from ai_engine.model_loader import ModelsUnavailableError, get_detector, get_embedder
from ai_engine.preprocessing import ImageValidationError, validate_image
from ai_engine.similarity import to_bytes
from backend.config import get_settings
from backend.dependencies import get_current_user, require_admin
from backend.schemas.schemas import PersonBase, PersonOut, PersonUpdate
from backend.services import storage
from backend.services.audit import log_action
from database.database import get_db
from database.models import FaceEmbedding, MissingPerson, User

router = APIRouter(prefix="/persons", tags=["persons"])


def person_out(p: MissingPerson, viewer: User) -> PersonOut:
    """Contact details are limited to admins and the user who created the record."""
    out = PersonOut.model_validate(p)
    if viewer.role != "admin" and viewer.id != p.created_by:
        out.contact_info = None
    return out


def _get_or_404(db: Session, person_id: int) -> MissingPerson:
    p = db.get(MissingPerson, person_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Record not found.")
    return p


@router.post("", response_model=PersonOut, status_code=status.HTTP_201_CREATED)
async def register_person(
    full_name: str = Form(...), age: int = Form(...), last_known_location: str = Form(...),
    contact_info: str = Form(...), gender: str | None = Form(None),
    date_last_seen: str | None = Form(None), description: str | None = Form(None),
    consent_confirmed: bool = Form(...), photo: UploadFile = File(...),
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    if not consent_confirmed:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "You must confirm you are authorized to register this record and photo.")
    try:
        data = PersonBase(full_name=full_name, age=age, gender=gender,
                          last_known_location=last_known_location, date_last_seen=date_last_seen,
                          contact_info=contact_info, description=description)
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, exc.errors(include_url=False, include_context=False))
    s = get_settings()
    try:
        img = validate_image(await photo.read(), s.max_upload_mb * 1024 * 1024)
        result = extract_embedding(img, get_detector(), get_embedder(), s.min_face_px, s.blur_threshold)
    except ImageValidationError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    except NoFaceError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    except ModelsUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))

    name = storage.save_image(img.data, img.extension)
    try:
        person = MissingPerson(**data.model_dump(), image_path=name, created_by=user.id)
        person.embeddings.append(FaceEmbedding(model_id=get_embedder().model_id, vector=to_bytes(result.embedding)))
        db.add(person)
        db.commit()
    except Exception:
        db.rollback()
        storage.delete_image(name)
        raise
    db.refresh(person)
    log_action(db, user.id, "person_registered", f"id={person.id}")
    return person_out(person, user)


@router.get("", response_model=list[PersonOut])
def list_persons(skip: int = 0, limit: int = 50, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    rows = db.query(MissingPerson).order_by(MissingPerson.id.desc()).offset(skip).limit(min(limit, 200)).all()
    return [person_out(p, user) for p in rows]


@router.get("/{person_id}", response_model=PersonOut)
def get_person(person_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return person_out(_get_or_404(db, person_id), user)


@router.put("/{person_id}", response_model=PersonOut)
def update_person(person_id: int, body: PersonUpdate, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    p = _get_or_404(db, person_id)
    if user.role != "admin" and user.id != p.created_by:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only edit records you created.")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    db.commit()
    log_action(db, user.id, "person_updated", f"id={p.id}")
    return person_out(p, user)


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_person(person_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    p = _get_or_404(db, person_id)
    image = p.image_path
    db.delete(p)  # embeddings are deleted with the record
    db.commit()
    storage.delete_image(image)
    log_action(db, admin.id, "person_deleted", f"id={person_id}")


@router.get("/{person_id}/photo")
def get_photo(person_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Photos are only served to authenticated users; the uploads folder is never public."""
    p = _get_or_404(db, person_id)
    try:
        path = storage.image_path(p.image_path)
    except ValueError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found.")
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found.")
    return FileResponse(path, headers={"Cache-Control": "private, no-store"})
