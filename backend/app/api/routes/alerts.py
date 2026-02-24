from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.db.models.alert import Alert
from app.db.models.user import User
from app.schemas.alert import AlertOut

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/", response_model=list[AlertOut])
def list_alerts(
    db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> list[AlertOut]:
    return db.query(Alert).order_by(Alert.trigger_time.desc()).limit(5000).all()


@router.patch("/{alert_id}/resolve", response_model=AlertOut)
def resolve_alert(
    alert_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
) -> AlertOut:
    alert = db.query(Alert).get(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.resolved = True
    alert.resolved_time = datetime.utcnow()
    db.commit()
    db.refresh(alert)
    return alert
