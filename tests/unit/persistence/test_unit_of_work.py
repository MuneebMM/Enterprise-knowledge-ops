"""Unit-of-work completion semantics without PostgreSQL."""

from typing import cast
from unittest.mock import Mock

from enterprise_knowledge_persistence.database import AsyncSessionFactory
from enterprise_knowledge_persistence.unit_of_work import SqlAlchemyUnitOfWork
from sqlalchemy.ext.asyncio import AsyncSession


class FakeSession:
    def __init__(self) -> None:
        self.begin_count = 0
        self.commit_count = 0
        self.rollback_count = 0
        self.close_count = 0

    async def begin(self) -> None:
        self.begin_count += 1

    async def commit(self) -> None:
        self.commit_count += 1

    async def rollback(self) -> None:
        self.rollback_count += 1

    async def close(self) -> None:
        self.close_count += 1


def factory_with_session() -> tuple[AsyncSessionFactory, FakeSession]:
    fake = FakeSession()
    session = cast(AsyncSession, fake)
    factory = cast(AsyncSessionFactory, Mock(return_value=session))
    return factory, fake


async def test_clean_exit_rolls_back_and_repositories_share_session() -> None:
    factory, session = factory_with_session()
    async with SqlAlchemyUnitOfWork(factory) as unit:
        assert cast(object, unit.documents._session) is session
        assert cast(object, unit.customers._session) is session

    assert session.rollback_count == 1
    assert session.commit_count == 0
    assert session.close_count == 1


async def test_explicit_commit_does_not_rollback_on_exit() -> None:
    factory, session = factory_with_session()
    async with SqlAlchemyUnitOfWork(factory) as unit:
        await unit.commit()

    assert session.commit_count == 1
    assert session.rollback_count == 0


async def test_exceptional_exit_rolls_back() -> None:
    factory, session = factory_with_session()

    try:
        async with SqlAlchemyUnitOfWork(factory):
            raise RuntimeError("failed")
    except RuntimeError:
        pass

    assert session.rollback_count == 1
