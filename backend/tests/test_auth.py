from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.rate_limit import auth_rate_limiter
from app.core.security import create_access_token, hash_password
from app.models.user import User


def _register(client: TestClient, email: str, username: str, password: str = "Password123!"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": password},
    )


def test_register_normalizes_email_and_enforces_user_role(
    client: TestClient, db_session: Session
) -> None:
    res = _register(client, "  Alice.Dev@Example.COM ", "alice_dev")
    assert res.status_code == 201
    data = res.json()["data"]
    assert data["email"] == "alice.dev@example.com"
    assert data["role"] == "USER"
    assert "password_hash" not in data

    dup = _register(client, "alice.dev@example.com", "alice_other")
    assert dup.status_code == 409

    # BR-01: cannot pass role in registration payload
    escalate = client.post(
        "/api/v1/auth/register",
        json={
            "email": "bob@example.com",
            "username": "bob_dev",
            "password": "Password123!",
            "role": "ADMIN",
        },
    )
    assert escalate.status_code == 422
    bob = db_session.execute(select(User).where(User.username == "bob_dev")).scalar_one_or_none()
    assert bob is None


def test_login_and_inactive_user_uniform_401(client: TestClient, db_session: Session) -> None:
    _register(client, "user1@example.com", "user1")
    inactive = User(
        email="inactive@example.com",
        username="inactive1",
        password_hash=hash_password("Password123!"),
        role="USER",
        is_active=False,
    )
    db_session.add(inactive)
    db_session.commit()

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "USER1@example.com", "password": "Password123!"},
    )
    assert ok.status_code == 200
    assert ok.json()["data"]["access_token"]

    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "user1@example.com", "password": "WrongPassword!"},
    )
    bad_inactive = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": "Password123!"},
    )
    assert bad_pw.status_code == 401
    assert bad_inactive.status_code == 401
    assert bad_pw.json()["error"]["code"] == bad_inactive.json()["error"]["code"]


def test_profile_me_and_token_validation(client: TestClient, db_session: Session) -> None:
    _register(client, "me@example.com", "me_user")
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "me@example.com", "password": "Password123!"},
    )
    token = login.json()["data"]["access_token"]
    user_id = login.json()["data"]["user"]["id"]

    # Unauthenticated -> 401
    assert client.get("/api/v1/users/me").status_code == 401

    # Expired token -> 401
    expired = create_access_token(user_id, "USER", expires_delta=timedelta(seconds=-10))
    assert (
        client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {expired}"}).status_code
        == 401
    )

    # Valid update -> 200 with private cache header
    patch = client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Nguyen Van Me", "bio": "Python dev"},
    )
    assert patch.status_code == 200
    assert patch.headers.get("cache-control") == "private, no-store"
    assert patch.json()["data"]["full_name"] == "Nguyen Van Me"

    # Extra role field rejected -> 422
    bad_patch = client.patch(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "ADMIN"},
    )
    assert bad_patch.status_code == 422

    # Request-ID header attached
    assert "x-request-id" in patch.headers


def test_auth_endpoints_enforce_rate_limit(client: TestClient, monkeypatch) -> None:
    _register(client, "ratelimit@example.com", "ratelimit_user")
    auth_rate_limiter.reset()
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_REQUESTS", 3)
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_WINDOW_SECONDS", 60)

    ip_a = {"X-Forwarded-For": "203.0.113.10"}
    for _ in range(3):
        resp = client.post(
            "/api/v1/auth/login",
            headers=ip_a,
            json={"email": "ratelimit@example.com", "password": "WrongPassword!"},
        )
        assert resp.status_code == 401

    limited = client.post(
        "/api/v1/auth/login",
        headers=ip_a,
        json={"email": "ratelimit@example.com", "password": "Password123!"},
    )
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    assert int(limited.headers["Retry-After"]) >= 1

    # Different client IP still gets served independently
    other_ip = client.post(
        "/api/v1/auth/login",
        headers={"X-Forwarded-For": "203.0.113.11"},
        json={"email": "ratelimit@example.com", "password": "Password123!"},
    )
    assert other_ip.status_code == 200
