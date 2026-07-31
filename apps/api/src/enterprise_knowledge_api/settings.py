"""Typed application configuration."""

from enum import StrEnum
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Supported deployment environments."""

    LOCAL = "local"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class LogLevel(StrEnum):
    """Supported standard-library logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Settings(BaseSettings):
    """Validated process settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="EKO_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    environment: Environment
    log_level: LogLevel = LogLevel.INFO
    service_name: str = Field(default="enterprise-knowledge-api", min_length=1)

    @model_validator(mode="after")
    def reject_debug_logging_in_production(self) -> Self:
        """Prevent an unsafe verbose logging default in production."""
        if self.environment is Environment.PRODUCTION and self.log_level is LogLevel.DEBUG:
            raise ValueError("EKO_LOG_LEVEL cannot be DEBUG in production")
        return self
