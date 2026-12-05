from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.api.v1.endpoints import health
from app.main import app

client = TestClient(app)


def test_health_check_returns_200_and_standard_envelope(monkeypatch) -> None:
    monkeypatch.setattr(health, "database_ready", lambda: True)
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "healthy"


def test_health_returns_503_if_database_is_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(health, "database_ready", lambda: False)
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json() == {
        "success": False,
        "error": {
            "code": "SERVICE_UNAVAILABLE",
            "message": "Dịch vụ chưa sẵn sàng.",
            "details": None,
        },
    }


def test_readiness_executes_query_and_closes_connection(monkeypatch) -> None:
    from app.services import health as service

    calls = []

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            calls.append("closed")

        def execute(self, statement):
            calls.append(str(statement))

    monkeypatch.setattr(service.readiness_engine, "connect", Connection)
    assert service.database_ready()
    assert calls == ["SELECT 1", "closed"]


def test_readiness_catches_connection_failure(monkeypatch) -> None:
    from app.services import health as service

    def unavailable():
        raise OperationalError("SELECT 1", {}, Exception("private-connection-detail"))

    monkeypatch.setattr(service.readiness_engine, "connect", unavailable)
    assert not service.database_ready()
