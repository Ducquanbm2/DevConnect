from typing import Literal, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

UNSAFE_JWT_SECRETS = {
    "dev-secret-key-change-in-production",
    "dev-secret-key-change-in-prod",
    "change-this-super-secret-jwt-key-in-production",
}


class Settings(BaseSettings):
    PROJECT_NAME: str = "DevConnect API"
    VERSION: str = "1.0.0"
    ENVIRONMENT: Literal["development", "test", "staging", "demo", "production"] = "development"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "postgresql+psycopg://devconnect:devconnect_secret@localhost:5432/devconnect_db"

    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production"
    JWT_ALGORITHM: Literal["HS256", "HS384", "HS512"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, gt=0)

    CORS_ORIGINS: str = (
        "http://localhost:8080,http://127.0.0.1:8080,http://localhost:3000,http://127.0.0.1:3000"
    )
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 5
    MAX_UPLOAD_PIXELS: int = 25_000_000
    ADMIN_SEED_PASSWORD: str | None = None

    AUTH_RATE_LIMIT_ENABLED: bool = True
    AUTH_RATE_LIMIT_REQUESTS: int = Field(default=30, ge=1)
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1)

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    @field_validator("ENVIRONMENT", mode="before")
    @classmethod
    def normalize_environment(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("ADMIN_SEED_PASSWORD", mode="before")
    @classmethod
    def blank_seed_password_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def require_deployed_secret(self) -> Self:
        if self.ENVIRONMENT not in {"development", "test"}:
            minimum = {"HS256": 32, "HS384": 48, "HS512": 64}[self.JWT_ALGORITHM]
            secret = self.JWT_SECRET_KEY
            if (
                secret.strip() in UNSAFE_JWT_SECRETS
                or len(secret.strip().encode()) < minimum
                or len(set(secret)) < 8
            ):
                raise ValueError(
                    "A non-default signing secret is required outside development/test"
                )
            if self.ADMIN_SEED_PASSWORD is not None:
                raise ValueError(
                    "ADMIN_SEED_PASSWORD must not be set outside development/test environments"
                )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
