import os
import shutil
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401
from app.core.config import settings
from app.core.rate_limit import auth_rate_limiter
from app.db.base import Base
from app.db.session import get_db
from app.main import app


def _writable_temp_root() -> Path:
    base = Path(__file__).resolve().parent.parent / ".pytest_cache" / "runtime_tmp"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _build_test_engine():
    db_url = os.environ.get("TEST_DATABASE_URL")
    if not db_url and os.environ.get("ENVIRONMENT", "").lower() == "test":
        db_url = os.environ.get("DATABASE_URL")

    if db_url and db_url.startswith("postgresql"):
        engine = create_engine(db_url, pool_pre_ping=True)
        return engine, False, None

    tmp_dir = Path(tempfile.mkdtemp(prefix="db_", dir=_writable_temp_root()))
    sqlite_path = tmp_dir / "test.db"
    engine = create_engine(
        f"sqlite:///{sqlite_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine, True, tmp_dir


test_engine, _is_sqlite, _sqlite_dir = _build_test_engine()
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def isolated_upload_dir(monkeypatch) -> Generator[Path, None, None]:
    auth_rate_limiter.reset()
    upload_dir = Path(tempfile.mkdtemp(prefix="uploads_", dir=_writable_temp_root()))
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(upload_dir))
    try:
        yield upload_dir
    finally:
        auth_rate_limiter.reset()
        shutil.rmtree(upload_dir, ignore_errors=True)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
