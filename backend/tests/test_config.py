import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize("environment", ["production", "staging", "demo", " Production "])
@pytest.mark.parametrize("secret", ["dev-secret-key-change-in-production", "short", " " * 40])
def test_deployed_environment_rejects_unsafe_secret(environment: str, secret: str) -> None:
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT=environment, JWT_SECRET_KEY=secret, _env_file=None)


def test_production_accepts_supplied_secret() -> None:
    config = Settings(
        ENVIRONMENT="production", JWT_SECRET_KEY="local-test-key-" + "9b7d" * 12, _env_file=None
    )
    assert config.ENVIRONMENT == "production"


def test_unknown_environment_is_not_a_development_fallback() -> None:
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="prodution", _env_file=None)


@pytest.mark.parametrize("environment", ["development", "test"])
def test_local_environment_can_use_scaffold_defaults(environment: str) -> None:
    assert Settings(ENVIRONMENT=environment, _env_file=None).ENVIRONMENT == environment
