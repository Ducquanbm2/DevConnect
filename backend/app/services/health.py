"""Bounded database readiness probe, separate from HTTP and the business pool."""

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

from app.core.config import settings

readiness_engine = create_engine(
    settings.DATABASE_URL,
    poolclass=NullPool,
    connect_args={"connect_timeout": 2, "options": "-c statement_timeout=2000"},
)


def database_ready() -> bool:
    """Return readiness without exposing credentials or driver errors to clients."""
    try:
        with readiness_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False
