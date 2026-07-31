"""Typed database configuration without engine side effects."""

from typing import Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Validated PostgreSQL connection and pool settings."""

    model_config = SettingsConfigDict(
        env_prefix="EKO_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    database_url: SecretStr
    database_echo: bool = False
    database_pool_size: int = Field(default=5, ge=1)
    database_max_overflow: int = Field(default=10, ge=0)
    database_pool_timeout_seconds: float = Field(default=30.0, gt=0)
    database_pool_recycle_seconds: int = Field(default=1800, ge=-1)
    database_statement_timeout_ms: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def require_async_psycopg_url(self) -> Self:
        """Prevent accidentally configuring a sync or non-PostgreSQL driver."""
        url = self.database_url.get_secret_value()
        if not url.startswith("postgresql+psycopg://"):
            raise ValueError("EKO_DATABASE_URL must use postgresql+psycopg://")
        return self
