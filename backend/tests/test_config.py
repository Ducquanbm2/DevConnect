import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize("environment", ["production", "staging", "demo", " Production "])
@pytest.mark.parametrize(
    "secret",
    [
        "dev-secret-key-change-in-production",
        "dev-secret-key-change-in-prod",
        "change-this-super-secret-jwt-key-in-production",
        "short",
        " " * 40,
    ],
)
def test_deployed_environment_rejects_unsafe_secret(environment: str, secret: str) -> None:
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT=environment,
            JWT_SECRET_KEY=secret,
            ADMIN_SEED_PASSWORD=None,
            _env_file=None,
        )


def test_deployed_environment_rejects_seed_password_and_accepts_blank() -> None:
    valid_secret = "prod-strong-key-" + "a8c2" * 12
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            JWT_SECRET_KEY=valid_secret,
            ADMIN_SEED_PASSWORD="AdminPass123!",
            _env_file=None,
        )
    clean = Settings(
        ENVIRONMENT="production",
        JWT_SECRET_KEY=valid_secret,
        ADMIN_SEED_PASSWORD="   ",
        _env_file=None,
    )
    assert clean.ADMIN_SEED_PASSWORD is None


def test_production_accepts_supplied_secret() -> None:
    config = Settings(
        ENVIRONMENT="production",
        JWT_SECRET_KEY="local-test-key-" + "9b7d" * 12,
        ADMIN_SEED_PASSWORD=None,
        _env_file=None,
    )
    assert config.ENVIRONMENT == "production"


def test_unknown_environment_is_not_a_development_fallback() -> None:
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="prodution", _env_file=None)


@pytest.mark.parametrize("environment", ["development", "test"])
def test_local_environment_can_use_scaffold_defaults(environment: str) -> None:
    assert Settings(ENVIRONMENT=environment, _env_file=None).ENVIRONMENT == environment


def test_cors_preflight_allows_nginx_demo_origin() -> None:
    from fastapi.testclient import TestClient

    from app.main import create_app

    cfg = Settings(ENVIRONMENT="development", _env_file=None)
    assert "http://localhost:8080" in cfg.cors_origin_list

    with TestClient(create_app()) as test_client:
        res = test_client.options(
            "/api/v1/auth/login",
            headers={
                "Origin": "http://localhost:8080",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization",
            },
        )
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == "http://localhost:8080"
