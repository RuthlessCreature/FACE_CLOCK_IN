from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_admin
from app.core.config import get_settings
from app.db.models.rule import RuleConfig
from app.db.models.user import User
from app.schemas.rule import RuleOut, RuleUpdate

router = APIRouter(prefix="/rules", tags=["rules"])


def _get_or_create_rules(db: Session) -> RuleConfig:
    settings = get_settings()
    rules = db.query(RuleConfig).order_by(RuleConfig.id.desc()).first()
    if not rules:
        rules = RuleConfig(
            checkin_interval_minutes=settings.CHECKIN_INTERVAL_MINUTES,
            lock_timeout_seconds=settings.LOCK_TIMEOUT_SECONDS,
            similarity_threshold=settings.SIMILARITY_THRESHOLD,
        )
        db.add(rules)
        db.commit()
        db.refresh(rules)
    return rules


@router.get("/", response_model=RuleOut)
def get_rules(db: Session = Depends(get_db), _: User = Depends(get_current_user)) -> RuleOut:
    return _get_or_create_rules(db)


@router.put("/", response_model=RuleOut)
def update_rules(
    payload: RuleUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> RuleOut:
    rules = _get_or_create_rules(db)
    rules.checkin_interval_minutes = payload.checkin_interval_minutes
    rules.lock_timeout_seconds = payload.lock_timeout_seconds
    rules.similarity_threshold = payload.similarity_threshold
    db.commit()
    db.refresh(rules)
    return rules
