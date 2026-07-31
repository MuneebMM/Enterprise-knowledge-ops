"""Explicit asynchronous unit-of-work port."""

from types import TracebackType
from typing import Protocol, Self

from enterprise_knowledge_application.repositories import (
    ContractRepository,
    CustomerRepository,
    DocumentRepository,
    RoleRepository,
    SourceACLRepository,
    SupportTicketRepository,
    TenantRepository,
    UserRepository,
)


class UnitOfWork(Protocol):
    tenants: TenantRepository
    users: UserRepository
    roles: RoleRepository
    source_acls: SourceACLRepository
    documents: DocumentRepository
    customers: CustomerRepository
    contracts: ContractRepository
    support_tickets: SupportTicketRepository

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...
