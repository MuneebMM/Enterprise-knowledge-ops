"""Concrete one-session asynchronous unit of work."""

from types import TracebackType
from typing import Self

from enterprise_knowledge_application.exceptions import InvalidRepositoryOperationError
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from enterprise_knowledge_persistence.database import AsyncSessionFactory
from enterprise_knowledge_persistence.errors import translate_database_error
from enterprise_knowledge_persistence.repositories import (
    SqlAlchemyContractRepository,
    SqlAlchemyCustomerRepository,
    SqlAlchemyDocumentRepository,
    SqlAlchemyRoleRepository,
    SqlAlchemySourceACLRepository,
    SqlAlchemySupportTicketRepository,
    SqlAlchemyTenantRepository,
    SqlAlchemyUserRepository,
)


class SqlAlchemyUnitOfWork:
    """A single explicit transaction shared by typed repositories."""

    def __init__(self, session_factory: AsyncSessionFactory) -> None:
        self._session_factory = session_factory
        self._session: AsyncSession | None = None
        self._completed = False

    async def __aenter__(self) -> Self:
        if self._session is not None:
            raise InvalidRepositoryOperationError("Unit of work is already active")
        session = self._session_factory()
        await session.begin()
        self._session = session
        self._completed = False
        self.tenants = SqlAlchemyTenantRepository(session)
        self.users = SqlAlchemyUserRepository(session)
        self.roles = SqlAlchemyRoleRepository(session)
        self.source_acls = SqlAlchemySourceACLRepository(session)
        self.documents = SqlAlchemyDocumentRepository(session)
        self.customers = SqlAlchemyCustomerRepository(session)
        self.contracts = SqlAlchemyContractRepository(session)
        self.support_tickets = SqlAlchemySupportTicketRepository(session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        del exc_type, exc_value, traceback
        session = self._require_active()
        try:
            if not self._completed:
                await session.rollback()
        finally:
            await session.close()
            self._session = None

    def _require_active(self) -> AsyncSession:
        if self._session is None:
            raise InvalidRepositoryOperationError("Unit of work is not active")
        return self._session

    async def commit(self) -> None:
        session = self._require_active()
        if self._completed:
            raise InvalidRepositoryOperationError("Unit of work transaction is complete")
        try:
            await session.commit()
        except DBAPIError as error:
            await session.rollback()
            self._completed = True
            raise translate_database_error(error) from error
        self._completed = True

    async def rollback(self) -> None:
        session = self._require_active()
        if self._completed:
            raise InvalidRepositoryOperationError("Unit of work transaction is complete")
        await session.rollback()
        self._completed = True
