"""Isolated PostgreSQL integration fixtures."""

import asyncio
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass

import pytest
from alembic import command
from alembic.config import Config
from enterprise_knowledge_persistence.config import DatabaseSettings
from enterprise_knowledge_persistence.database import (
    AsyncSessionFactory,
    create_engine,
    create_session_factory,
    dispose_engine,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

pytestmark = pytest.mark.integration

TABLES = (
    "source_acl_users, source_acl_roles, source_acls, support_tickets, contracts, "
    "customers, document_versions, documents, source_registry, user_roles, "
    "role_permissions, roles, users, tenants"
)


@dataclass(frozen=True, slots=True)
class PostgresHarness:
    engine: AsyncEngine
    sessions: AsyncSessionFactory


def _test_database_url() -> str:
    url = os.getenv("EKO_TEST_DATABASE_URL")
    if not url:
        pytest.skip("EKO_TEST_DATABASE_URL is not configured")
    database_name = url.rsplit("/", 1)[-1].partition("?")[0]
    if not database_name.endswith("_test"):
        pytest.fail("Integration database name must end with _test")
    configured_developer_url = os.getenv("EKO_DATABASE_URL")
    if configured_developer_url == url:
        pytest.fail("EKO_TEST_DATABASE_URL must differ from EKO_DATABASE_URL")
    return url


def _migrate(url: str, revision: str) -> None:
    previous = os.environ.get("EKO_DATABASE_URL")
    os.environ["EKO_DATABASE_URL"] = url
    try:
        command.upgrade(Config("alembic.ini"), revision)
    finally:
        if previous is None:
            os.environ.pop("EKO_DATABASE_URL", None)
        else:
            os.environ["EKO_DATABASE_URL"] = previous


@pytest.fixture(scope="session")
async def postgres_harness() -> AsyncIterator[PostgresHarness]:
    url = _test_database_url()
    await asyncio.to_thread(_migrate, url, "head")
    settings = DatabaseSettings(database_url=url, _env_file=None)
    engine = create_engine(settings)
    harness = PostgresHarness(engine=engine, sessions=create_session_factory(engine))
    yield harness
    await dispose_engine(engine)


@pytest.fixture(autouse=True)
async def clean_database(postgres_harness: PostgresHarness) -> AsyncIterator[None]:
    async with postgres_harness.engine.begin() as connection:
        await connection.execute(text(f"TRUNCATE TABLE {TABLES} CASCADE"))
    yield
    async with postgres_harness.engine.begin() as connection:
        await connection.execute(text(f"TRUNCATE TABLE {TABLES} CASCADE"))
