"""Database engine, session factory and declarative base.

Alembic migrations are the source of truth for the production schema. The
``init_db`` helper (``create_all``) exists only as a convenience for local
development and the test suite; it never replaces migrations.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# SQLite needs check_same_thread disabled for FastAPI's threaded request model.
_connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)

engine = create_engine(
    settings.database_url,
    connect_args=_connect_args,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    future=True,
)


class Base(DeclarativeBase):
    """Declarative base shared by all ORM models."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a scoped database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables from the ORM metadata (dev/test convenience only)."""
    # Importing the models module registers every table on ``Base.metadata``.
    from app import models  # noqa: F401  (import for side effects)

    Base.metadata.create_all(bind=engine)
