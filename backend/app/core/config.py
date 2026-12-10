from typing import Literal, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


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

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    @field_validator("ENVIRONMENT", mode="before")
    @classmethod
    def normalize_environment(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @model_validator(mode="after")
    def require_deployed_secret(self) -> Self:
        if self.ENVIRONMENT not in {"development", "test"}:
            minimum = {"HS256": 32, "HS384": 48, "HS512": 64}[self.JWT_ALGORITHM]
            secret = self.JWT_SECRET_KEY
            if (
                secret == "dev-secret-key-change-in-production"
                or len(secret.strip().encode()) < minimum
                or len(set(secret)) < 8
            ):
                raise ValueError(
                    "A non-default signing secret is required outside development/test"
                )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
