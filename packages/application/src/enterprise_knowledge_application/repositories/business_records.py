"""Business-record repository ports."""

from typing import Protocol
from uuid import UUID

from enterprise_knowledge_domain import Contract, Customer, SupportTicket


class CustomerRepository(Protocol):
    async def add(self, customer: Customer) -> None: ...

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> Customer | None: ...

    async def get_by_external_reference(
        self, *, tenant_id: UUID, external_reference: str
    ) -> Customer | None: ...


class ContractRepository(Protocol):
    async def add(self, contract: Contract) -> None: ...

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> Contract | None: ...

    async def list_by_customer(
        self, *, tenant_id: UUID, customer_id: UUID, limit: int, offset: int = 0
    ) -> tuple[Contract, ...]: ...


class SupportTicketRepository(Protocol):
    async def add(self, ticket: SupportTicket) -> None: ...

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> SupportTicket | None: ...

    async def get_by_external_reference(
        self, *, tenant_id: UUID, external_reference: str
    ) -> SupportTicket | None: ...

    async def list_by_customer(
        self, *, tenant_id: UUID, customer_id: UUID, limit: int, offset: int = 0
    ) -> tuple[SupportTicket, ...]: ...
