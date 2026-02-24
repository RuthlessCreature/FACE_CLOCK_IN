import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.core.security import get_password_hash
from app.db.models.user import User
from app.schemas.user import UserCreate, UserOut
from app.services.face.embeddings import serialize_embedding
from app.services.face.enrollment import get_face_enrollment_service

router = APIRouter(prefix="/users", tags=["users"])


class EmbeddingIn(BaseModel):
    embedding: list[float]


class UserBatchCreate(BaseModel):
    users: list[UserCreate]
    overwrite_existing: bool = False


@router.get("/", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(require_admin)) -> list[UserOut]:
    return db.query(User).all()


@router.post("/", response_model=UserOut)
def create_user(
    payload: UserCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)
) -> UserOut:
    user = _create_or_update_user(db, payload, overwrite=False)
    db.commit()
    db.refresh(user)
    return user


@router.post("/batch", response_model=list[UserOut])
def create_users_batch(
    payload: UserBatchCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[UserOut]:
    saved: list[User] = []
    for item in payload.users:
        try:
            user = _create_or_update_user(db, item, overwrite=payload.overwrite_existing)
        except ValueError:
            continue
        saved.append(user)

    db.commit()
    for user in saved:
        db.refresh(user)
    return saved


@router.post("/{user_id}/embedding", response_model=UserOut)
def upload_embedding(
    user_id: int,
    payload: EmbeddingIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> UserOut:
    user = db.query(User).get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    vector = np.array(payload.embedding, dtype="float32")
    if vector.size != 512:
        raise HTTPException(status_code=400, detail="Embedding must be 512-d")
    user.face_embedding = serialize_embedding(vector)
    db.commit()
    db.refresh(user)
    return user


@router.post("/{user_id}/face-image", response_model=UserOut)
async def upload_face_image(
    user_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> UserOut:
    user = db.query(User).get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")

    enrollment = get_face_enrollment_service()
    try:
        embedding = enrollment.extract_embedding(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    user.face_embedding = serialize_embedding(embedding)
    db.commit()
    db.refresh(user)
    return user


def _create_or_update_user(db: Session, payload: UserCreate, overwrite: bool) -> User:
    existing = db.query(User).filter(User.employee_id == payload.employee_id).first()
    if existing:
        if not overwrite:
            raise ValueError("employee_id already exists")
        existing.name = payload.name
        existing.role = payload.role
        existing.status = payload.status
        existing.hashed_password = get_password_hash(payload.password)
        return existing

    user = User(
        name=payload.name,
        employee_id=payload.employee_id,
        role=payload.role,
        status=payload.status,
        hashed_password=get_password_hash(payload.password),
    )
    db.add(user)
    return user
