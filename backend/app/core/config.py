from functools import lru_cache
from typing import Optional

from pydantic import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "FaceClockIn"
    ENV: str = "prod"
    API_V1_STR: str = "/api/v1"

    MYSQL_HOST: str = "mysql"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "faceclock"
    MYSQL_PASSWORD: str = "faceclock"
    MYSQL_DB: str = "faceclock"
    SQLALCHEMY_DATABASE_URI: Optional[str] = None

    REDIS_URL: str = "redis://redis:6379/0"

    JWT_SECRET_KEY: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    VIDEO_STORAGE_PATH: str = "/data/video"
    VIDEO_RETENTION_DAYS: int = 90

    CHECKIN_INTERVAL_MINUTES: int = 120
    LOCK_TIMEOUT_SECONDS: int = 240
    SIMILARITY_THRESHOLD: float = 0.4
    TRACK_COOLDOWN_SECONDS: int = 10

    STREAM_RECONNECT_SECONDS: int = 5
    INFERENCE_FRAME_WIDTH: int = 1920
    INFERENCE_FRAME_HEIGHT: int = 1080
    WORKER_TARGET_FPS: int = 10
    FRAME_SKIP: int = 0

    ENROLL_MIN_DET_SCORE: float = 0.6

    LIVENESS_ENABLED: bool = False
    LIVENESS_URL: str = ""
    LIVENESS_TIMEOUT_SECONDS: int = 5
    LIVENESS_SCORE_THRESHOLD: float = 0.5
    LIVENESS_FAIL_OPEN: bool = False

    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None

    LOG_PATH: str = "/var/log/faceclock/app.log"

    class Config:
        env_file = ".env"
        case_sensitive = False

    @property
    def sqlalchemy_database_uri(self) -> str:
        if self.SQLALCHEMY_DATABASE_URI:
            return self.SQLALCHEMY_DATABASE_URI
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"
        )

    @property
    def celery_broker_url(self) -> str:
        return self.CELERY_BROKER_URL or self.REDIS_URL

    @property
    def celery_result_backend(self) -> str:
        return self.CELERY_RESULT_BACKEND or self.REDIS_URL


@lru_cache
def get_settings() -> Settings:
    return Settings()
