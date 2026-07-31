"""Alembic upgrade and downgrade against a newly created PostgreSQL database."""

import os
from uuid import uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy.engine import make_url

pytestmark = pytest.mark.integration


def test_empty_database_upgrade_downgrade_and_reupgrade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    admin_url = os.getenv("EKO_TEST_ADMIN_DATABASE_URL")
    if not admin_url:
        pytest.skip("EKO_TEST_ADMIN_DATABASE_URL is not configured")
    database_name = f"eko_{uuid4().hex}_test"
    psycopg_admin_url = admin_url.replace("postgresql+psycopg://", "postgresql://", 1)
    test_database_url = make_url(admin_url).set(database=database_name)
    test_url = test_database_url.render_as_string(hide_password=False)
    psycopg_test_url = test_url.replace("postgresql+psycopg://", "postgresql://", 1)

    with psycopg.connect(psycopg_admin_url, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database_name)))
    try:
        monkeypatch.setenv("EKO_DATABASE_URL", test_url)
        config = Config("alembic.ini")
        command.upgrade(config, "head")
        with psycopg.connect(psycopg_test_url) as connection:
            assert connection.execute("SELECT to_regclass('public.documents')").fetchone() == (
                "documents",
            )

        command.downgrade(config, "base")
        with psycopg.connect(psycopg_test_url) as connection:
            assert connection.execute("SELECT to_regclass('public.documents')").fetchone() == (
                None,
            )

        command.upgrade(config, "head")
        with psycopg.connect(psycopg_test_url) as connection:
            assert connection.execute("SELECT to_regclass('public.documents')").fetchone() == (
                "documents",
            )
    finally:
        with psycopg.connect(psycopg_admin_url, autocommit=True) as connection:
            connection.execute(
                sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(database_name))
            )
