"""Database connection. Tables are defined in app/models."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

engine = create_engine(
    settings.database_url,
    # The refresh job runs in a background thread while pages keep reading.
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def _sqlite_pragmas(dbapi_connection, _record) -> None:
    cursor = dbapi_connection.cursor()
    # WAL lets pages read the old data while a refresh is writing the new data.
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    """Create any missing tables. The database is a local cache, so a schema
    change can always be handled by deleting the file and refreshing."""
    from app import models  # noqa: F401  (registers the tables)

    settings.database_file.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
