from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.core.security import get_password_hash
from app.db.models.checkin_log import CheckinLog
from app.db.models.station import Station, StationStatus
from app.db.models.user import User, UserRole, UserStatus
from app.schemas.station import StationOut
from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/sim", tags=["simulator"])

SIM_EMPLOYEE_ID = "sim_user"
SIM_PASSWORD = "sim123456"


class BootstrapOut(BaseModel):
    stations: list[StationOut]
    sim_user_id: int


class ActionOut(BaseModel):
    ok: bool = True
    station: StationOut
    checkin_id: int | None = None


class FlashIn(BaseModel):
    user_id: int | None = None
    similarity: float = Field(default=0.95, ge=0.0, le=1.0)


def _station_payload(station: Station) -> dict:
    status = station.status.value if hasattr(station.status, "value") else station.status
    return {
        "id": station.id,
        "name": station.name,
        "status": status,
        "camera_url": station.camera_url,
        "last_checkin_time": station.last_checkin_time.isoformat()
        if station.last_checkin_time
        else None,
        "last_seen_time": station.last_seen_time.isoformat() if station.last_seen_time else None,
    }


def _get_station_or_404(db: Session, station_id: int) -> Station:
    station = db.query(Station).get(station_id)
    if not station:
        raise HTTPException(status_code=404, detail="Station not found")
    return station


def _ensure_sim_user(db: Session) -> User:
    user = db.query(User).filter(User.employee_id == SIM_EMPLOYEE_ID).first()
    if user:
        return user

    user = User(
        name="Simulator User",
        employee_id=SIM_EMPLOYEE_ID,
        role=UserRole.USER,
        status=UserStatus.ACTIVE,
        hashed_password=get_password_hash(SIM_PASSWORD),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _resolve_user(db: Session, user_id: int | None) -> User:
    if user_id is None:
        return _ensure_sim_user(db)
    user = db.query(User).get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/bootstrap", response_model=BootstrapOut)
def bootstrap(
    count: int = Query(12, ge=1, le=24),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> BootstrapOut:
    sim_user = _ensure_sim_user(db)
    stations: list[Station] = []

    for idx in range(1, count + 1):
        camera_url = f"sim://channel/{idx:02d}"
        station = db.query(Station).filter(Station.camera_url == camera_url).first()
        if not station:
            station = Station(
                name=f"SIM-{idx:02d}",
                camera_url=camera_url,
                status=StationStatus.OFFLINE,
            )
            db.add(station)
            db.flush()
        stations.append(station)

    db.commit()
    for station in stations:
        db.refresh(station)

    return BootstrapOut(stations=stations, sim_user_id=sim_user.id)


@router.post("/stations/{station_id}/start", response_model=ActionOut)
async def start_stream(
    station_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> ActionOut:
    station = _get_station_or_404(db, station_id)
    station.status = StationStatus.NORMAL
    station.last_seen_time = datetime.utcnow()
    db.commit()
    db.refresh(station)
    await ws_manager.broadcast({"type": "station_update", "data": _station_payload(station)})
    return ActionOut(station=station)


@router.post("/stations/{station_id}/stop", response_model=ActionOut)
async def stop_stream(
    station_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> ActionOut:
    station = _get_station_or_404(db, station_id)
    station.status = StationStatus.OFFLINE
    db.commit()
    db.refresh(station)
    await ws_manager.broadcast({"type": "station_update", "data": _station_payload(station)})
    return ActionOut(station=station)


@router.post("/stations/{station_id}/heartbeat", response_model=ActionOut)
async def heartbeat(
    station_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> ActionOut:
    station = _get_station_or_404(db, station_id)
    station.status = StationStatus.NORMAL
    station.last_seen_time = datetime.utcnow()
    db.commit()
    db.refresh(station)
    await ws_manager.broadcast({"type": "station_update", "data": _station_payload(station)})
    return ActionOut(station=station)


@router.post("/stations/{station_id}/flash", response_model=ActionOut)
async def flash_face(
    station_id: int,
    payload: FlashIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> ActionOut:
    station = _get_station_or_404(db, station_id)
    user = _resolve_user(db, payload.user_id)

    now = datetime.utcnow()
    station.last_seen_time = now
    station.last_checkin_time = now
    station.status = StationStatus.NORMAL

    log = CheckinLog(
        user_id=user.id,
        station_id=station.id,
        similarity=float(payload.similarity),
        snapshot_path="sim://flash-face",
    )
    db.add(log)
    db.commit()
    db.refresh(station)
    db.refresh(log)
    await ws_manager.broadcast({"type": "station_update", "data": _station_payload(station)})
    return ActionOut(station=station, checkin_id=log.id)
