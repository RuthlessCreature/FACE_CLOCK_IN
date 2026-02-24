from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.db.models.user import User

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/")
def health(_: User = Depends(get_current_user)) -> dict:
    return {"status": "ok"}
