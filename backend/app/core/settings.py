from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="FINLIT_", env_file=ROOT / ".env", env_file_encoding="utf-8",
        hide_input_in_errors=True,
    )
    environment: Literal["development", "test", "production"] = "development"
    database_url: SecretStr = SecretStr("postgresql+psycopg://localhost:5432/finlit")
    cors_origins: list[str] = Field(default_factory=list)
    auth_enabled: bool = False
    app_origin: str = "http://127.0.0.1:3000"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @field_validator("database_url")
    @classmethod
    def validate_database(cls, value: SecretStr) -> SecretStr:
        from sqlalchemy.exc import ArgumentError

        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("Invalid database URL") from None
        if url.drivername != "postgresql+psycopg" or not url.database:
            raise ValueError("Expected a named PostgreSQL database with the psycopg driver")
        return value

    @field_validator("app_origin")
    @classmethod
    def validate_origin(cls, origin: str) -> str:
        cls.validate_origins([origin])
        url = urlsplit(origin)
        if url.scheme != "https" and url.hostname not in {"127.0.0.1", "localhost"}:
            raise ValueError("HTTPS required outside loopback")
        return origin

    @field_validator("cors_origins")
    @classmethod
    def validate_origins(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            url = urlsplit(origin)
            if (url.scheme not in {"http", "https"} or not url.hostname or
                url.username is not None or url.password is not None or "*" in origin or
                url.path or url.query or url.fragment or any(c.isspace() for c in origin)):
                raise ValueError("CORS requires individual HTTP(S) origins")
            _ = url.port
        return origins
