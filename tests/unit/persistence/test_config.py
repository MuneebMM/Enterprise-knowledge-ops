"""Database configuration behavior."""

import pytest
from enterprise_knowledge_persistence.config import DatabaseSettings
from pydantic import ValidationError


def test_database_url_is_required_and_must_use_async_psycopg(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("EKO_DATABASE_URL", raising=False)
    with pytest.raises(ValidationError, match="database_url"):
        DatabaseSettings(_env_file=None)

    with pytest.raises(ValidationError, match=r"postgresql\+psycopg"):
        DatabaseSettings(database_url="sqlite:///local.db", _env_file=None)


def test_database_settings_are_typed_and_mask_credentials() -> None:
    settings = DatabaseSettings(
        database_url="postgresql+psycopg://user:secret@localhost/database",
        database_pool_size=7,
        database_statement_timeout_ms=2500,
        _env_file=None,
    )

    assert settings.database_pool_size == 7
    assert settings.database_statement_timeout_ms == 2500
    assert "secret" not in str(settings.database_url)
