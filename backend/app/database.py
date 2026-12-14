"""SQLAlchemy engine, session factory and helpers."""
from __future__ import annotations

import logging
from collections.abc import Generator

from sqlalchemy import Text, create_engine, text
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import BACKEND_DIR, get_settings

logger = logging.getLogger("briefready.database")


class Base(DeclarativeBase):
    pass


# TEXT on MySQL is limited to 64 KB; long project requests use MEDIUMTEXT there.
LongText = Text().with_variant(MEDIUMTEXT(), "mysql", "mariadb")


DEFAULT_SQLITE_FILE = BACKEND_DIR / "briefready.db"


def resolve_database_url(url: str) -> str:
    """No DATABASE_URL -> a local SQLite file (built into Python, nothing to install)."""
    return url or f"sqlite:///{DEFAULT_SQLITE_FILE.as_posix()}"


def _build_engine(url: str) -> Engine:
    if url in ("sqlite://", "sqlite:///:memory:"):
        # In-memory database shared across threads (used by the automated tests).
        return create_engine(url, connect_args={"check_same_thread": False}, poolclass=StaticPool)
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})
    return create_engine(url, pool_pre_ping=True, pool_recycle=280, pool_size=5, max_overflow=10)


DATABASE_URL = resolve_database_url(get_settings().database_url)
DATABASE_KIND = "sqlite" if DATABASE_URL.startswith("sqlite") else DATABASE_URL.split("+")[0].split(":")[0]
engine: Engine = _build_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables if they do not exist yet."""
    import app.models  # noqa: F401  (registers the models on Base.metadata)

    Base.metadata.create_all(bind=engine)


def check_db_connection() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # noqa: BLE001 - any failure means "not connected"
        logger.warning("Database connectivity check failed: %s", exc.__class__.__name__)
        return False
