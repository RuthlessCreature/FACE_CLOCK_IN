from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models.alert import Alert
from app.db.models.checkin_log import CheckinLog
from app.db.models.rule import RuleConfig
from app.db.models.station import Station, StationStatus
from app.services.ws_manager import ws_manager


class CheckinEngine:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def get_rules(self) -> RuleConfig:
        rules = self.db.query(RuleConfig).order_by(RuleConfig.id.desc()).first()
        if not rules:
            rules = RuleConfig(
                checkin_interval_minutes=self.settings.CHECKIN_INTERVAL_MINUTES,
                lock_timeout_seconds=self.settings.LOCK_TIMEOUT_SECONDS,
                similarity_threshold=self.settings.SIMILARITY_THRESHOLD,
            )
            self.db.add(rules)
            self.db.commit()
            self.db.refresh(rules)
        return rules

    def _is_duplicate(self, user_id: int, station_id: int, interval_minutes: int) -> bool:
        last = (
            self.db.query(CheckinLog)
            .filter(
                CheckinLog.user_id == user_id,
                CheckinLog.station_id == station_id,
            )
            .order_by(CheckinLog.timestamp.desc())
            .first()
        )
        if not last:
            return False
        delta = datetime.utcnow() - last.timestamp
        return delta.total_seconds() < interval_minutes * 60

    def process_recognition(
        self,
        station_id: int,
        user_id: int,
        similarity: float,
        snapshot_path: str | None = None,
    ) -> bool:
        rules = self.get_rules()
        if similarity < rules.similarity_threshold:
            return False
        if self._is_duplicate(user_id, station_id, rules.checkin_interval_minutes):
            return False

        station = self.db.query(Station).get(station_id)
        if not station:
            return False

        log = CheckinLog(
            user_id=user_id,
            station_id=station_id,
            similarity=similarity,
            snapshot_path=snapshot_path,
        )
        station.last_checkin_time = datetime.utcnow()
        station.status = StationStatus.NORMAL
        self.db.add(log)
        self.db.commit()
        self.db.refresh(station)

        ws_manager.broadcast_sync(
            {"type": "station_update", "data": self._station_payload(station)}
        )
        return True

    def lock_station(self, station_id: int, reason: str = "LOCKED") -> None:
        station = self.db.query(Station).get(station_id)
        if not station:
            return
        station.status = StationStatus.LOCKED
        alert = Alert(station_id=station_id, type=reason)
        self.db.add(alert)
        self.db.commit()
        self.db.refresh(station)

        ws_manager.broadcast_sync(
            {"type": "station_update", "data": self._station_payload(station)}
        )

    @staticmethod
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
