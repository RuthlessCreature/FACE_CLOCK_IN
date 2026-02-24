from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "faceclock",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.autodiscover_tasks(["app.tasks.periodic"])

celery_app.conf.beat_schedule = {
    "check-lockouts": {
        "task": "app.tasks.periodic.check_station_lockouts",
        "schedule": 60.0,
    },
    "check-reminders": {
        "task": "app.tasks.periodic.check_station_reminders",
        "schedule": 300.0,
    },
    "cleanup-storage": {
        "task": "app.tasks.periodic.cleanup_video_storage",
        "schedule": 3600.0,
    },
}
