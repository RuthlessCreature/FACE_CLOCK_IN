import csv
import io
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.db.models.checkin_log import CheckinLog
from app.db.models.user import User
from app.schemas.checkin import CheckinOut

router = APIRouter(prefix="/checkins", tags=["checkins"])


@router.get("/", response_model=list[CheckinOut])
def list_checkins(
    station_id: Optional[int] = None,
    user_id: Optional[int] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[CheckinOut]:
    query = db.query(CheckinLog)
    if station_id:
        query = query.filter(CheckinLog.station_id == station_id)
    if user_id:
        query = query.filter(CheckinLog.user_id == user_id)
    if start:
        query = query.filter(CheckinLog.timestamp >= start)
    if end:
        query = query.filter(CheckinLog.timestamp <= end)
    return query.order_by(CheckinLog.timestamp.desc()).limit(5000).all()


@router.get("/export")
def export_checkins(
    station_id: Optional[int] = None,
    user_id: Optional[int] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    query = db.query(CheckinLog)
    if station_id:
        query = query.filter(CheckinLog.station_id == station_id)
    if user_id:
        query = query.filter(CheckinLog.user_id == user_id)
    if start:
        query = query.filter(CheckinLog.timestamp >= start)
    if end:
        query = query.filter(CheckinLog.timestamp <= end)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "user_id", "station_id", "timestamp", "similarity", "snapshot_path"])
    for row in query.order_by(CheckinLog.timestamp.desc()).all():
        writer.writerow([
            row.id,
            row.user_id,
            row.station_id,
            row.timestamp.isoformat(),
            row.similarity,
            row.snapshot_path or "",
        ])

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=checkins.csv"},
    )
