import os

from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.db.base import Base


def _ensure_sqlite_parent(sqlite_uri: str) -> None:
    prefix = "sqlite:///"
    if not sqlite_uri.startswith(prefix):
        return
    db_path = sqlite_uri[len(prefix) :]
    if db_path == ":memory:":
        return
    parent = os.path.dirname(os.path.abspath(db_path))
    if parent:
        os.makedirs(parent, exist_ok=True)


def main() -> None:
    settings = get_settings()
    database_uri = settings.sqlalchemy_database_uri

    if database_uri.startswith("sqlite"):
        _ensure_sqlite_parent(database_uri)
        engine = create_engine(database_uri, connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=engine)
        print("SQLite database and tables ready.")
        return

    root_password = os.getenv("MYSQL_ROOT_PASSWORD")
    if root_password:
        root_uri = (
            f"mysql+pymysql://root:{root_password}"
            f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/"
        )
    else:
        root_uri = (
            f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
            f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/"
        )

    root_engine = create_engine(root_uri, isolation_level="AUTOCOMMIT")
    with root_engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {settings.MYSQL_DB}"))

    engine = create_engine(database_uri)
    Base.metadata.create_all(bind=engine)
    print("MySQL database and tables ready.")


if __name__ == "__main__":
    main()
