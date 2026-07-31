"""Application configuration behavior."""

from pathlib import Path

import pytest
from enterprise_knowledge_api.settings import Environment, LogLevel, Settings
from pydantic import ValidationError


def test_environment_is_required(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("EKO_ENVIRONMENT", raising=False)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ValidationError, match="environment"):
        Settings.model_validate({})


def test_settings_load_prefixed_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EKO_ENVIRONMENT", "staging")
    monkeypatch.setenv("EKO_LOG_LEVEL", "WARNING")

    settings = Settings.model_validate({})

    assert settings.environment is Environment.STAGING
    assert settings.log_level is LogLevel.WARNING


def test_debug_logging_is_rejected_in_production() -> None:
    with pytest.raises(ValidationError, match="cannot be DEBUG"):
        Settings(environment=Environment.PRODUCTION, log_level=LogLevel.DEBUG)
