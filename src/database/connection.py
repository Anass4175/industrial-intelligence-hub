"""SQLAlchemy engine, session factory, and connectivity check."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import UUID

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.config import settings

engine: Engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for future SQLAlchemy models."""


def check_database_connection() -> dict[str, Any]:
    """Return server identity details after successfully connecting."""
    statement = text("SELECT current_user, current_database(), version();")
    with engine.connect() as connection:
        return dict(connection.execute(statement).mappings().one())


@contextmanager
def tenant_session(organization_id: UUID) -> Iterator[Session]:
    """Yield a session scoped to one organization for its transaction."""
    session = SessionLocal()
    try:
        session.execute(
            text("SELECT set_config('app.current_organization_id', :org_id, true)"),
            {"org_id": str(organization_id)},
        )
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
