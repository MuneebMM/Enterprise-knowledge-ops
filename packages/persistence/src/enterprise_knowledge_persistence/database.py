"""Explicit async engine and session lifecycle."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from enterprise_knowledge_persistence.config import DatabaseSettings

type AsyncSessionFactory = async_sessionmaker[AsyncSession]


def create_engine(settings: DatabaseSettings) -> AsyncEngine:
    """Create an engine only when composition code explicitly requests one."""
    connect_args: dict[str, str] = {}
    if settings.database_statement_timeout_ms is not None:
        connect_args["options"] = f"-c statement_timeout={settings.database_statement_timeout_ms}"
    return create_async_engine(
        settings.database_url.get_secret_value(),
        echo=settings.database_echo,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_timeout=settings.database_pool_timeout_seconds,
        pool_recycle=settings.database_pool_recycle_seconds,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


def create_session_factory(engine: AsyncEngine) -> AsyncSessionFactory:
    """Create sessions that retain loaded scalar state after an explicit commit."""
    return async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def dispose_engine(engine: AsyncEngine) -> None:
    """Release all pooled connections."""
    await engine.dispose()


@asynccontextmanager
async def session_scope(factory: AsyncSessionFactory) -> AsyncIterator[AsyncSession]:
    """Internal session scope useful to composition and migration tooling."""
    async with factory() as session:
        yield session
