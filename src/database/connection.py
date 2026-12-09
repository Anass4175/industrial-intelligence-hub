"""SQLAlchemy engine, session factory, and connectivity check."""

from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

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
