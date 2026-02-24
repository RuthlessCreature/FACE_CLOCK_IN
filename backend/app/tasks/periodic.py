import os
from datetime import datetime, timedelta

from celery import shared_task

from app.core.config import get_settings
from app.db.models.alert import Alert
from app.db.models.rule import RuleConfig
from app.db.models.station import Station, StationStatus
from app.db.session import SessionLocal
from app.services.storage_config import get_or_create_storage_config


def _get_rules(db):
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


@shared_task(name="app.tasks.periodic.check_station_lockouts")
def check_station_lockouts() -> None:
    db = SessionLocal()
    try:
        rules = _get_rules(db)
        now = datetime.utcnow()
        stations = db.query(Station).all()
        for station in stations:
            if not station.last_checkin_time:
                continue
            idle = (now - station.last_checkin_time).total_seconds()
            if idle > rules.lock_timeout_seconds and station.status != StationStatus.LOCKED:
                station.status = StationStatus.LOCKED
                db.add(Alert(station_id=station.id, type="LOCKED"))
        db.commit()
    finally:
        db.close()


@shared_task(name="app.tasks.periodic.check_station_reminders")
def check_station_reminders() -> None:
    db = SessionLocal()
    try:
        rules = _get_rules(db)
        now = datetime.utcnow()
        stations = db.query(Station).all()
        for station in stations:
            if not station.last_checkin_time:
                continue
            idle = (now - station.last_checkin_time).total_seconds()
            if idle > rules.checkin_interval_minutes * 60:
                db.add(Alert(station_id=station.id, type="REMINDER"))
        db.commit()
    finally:
        db.close()


@shared_task(name="app.tasks.periodic.cleanup_video_storage")
def cleanup_video_storage() -> None:
    db = SessionLocal()
    try:
        storage = get_or_create_storage_config(db)
        base = storage.video_storage_path
        retention_days = storage.video_retention_days
    finally:
        db.close()

    if not os.path.isdir(base):
        return

    cutoff = datetime.utcnow() - timedelta(days=retention_days)
    for station_dir in os.listdir(base):
        station_path = os.path.join(base, station_dir)
        if not os.path.isdir(station_path):
            continue
        for date_dir in os.listdir(station_path):
            date_path = os.path.join(station_path, date_dir)
            if not os.path.isdir(date_path):
                continue
            try:
                date_val = datetime.strptime(date_dir, "%Y-%m-%d")
            except ValueError:
                continue
            if date_val < cutoff:
                try:
                    for root, dirs, files in os.walk(date_path, topdown=False):
                        for name in files:
                            os.remove(os.path.join(root, name))
                        for name in dirs:
                            os.rmdir(os.path.join(root, name))
                    os.rmdir(date_path)
                except OSError:
                    pass
