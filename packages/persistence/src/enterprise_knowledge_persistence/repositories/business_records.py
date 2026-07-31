"""SQLAlchemy business-record repositories."""

from collections.abc import Callable
from typing import TypeVar
from uuid import UUID

from enterprise_knowledge_domain import Contract, Customer, SourceType, SupportTicket
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from enterprise_knowledge_persistence.errors import database_operation
from enterprise_knowledge_persistence.mappers.business_records import (
    contract_to_domain,
    contract_to_model,
    customer_to_domain,
    customer_to_model,
    support_ticket_to_domain,
    support_ticket_to_model,
)
from enterprise_knowledge_persistence.models import (
    ContractModel,
    CustomerModel,
    SourceRegistryModel,
    SupportTicketModel,
)
from enterprise_knowledge_persistence.repositories.common import flush, validate_page

ModelT = TypeVar("ModelT", ContractModel, CustomerModel, SupportTicketModel)
DomainT = TypeVar("DomainT", Contract, Customer, SupportTicket)


async def _one_or_none(
    session: AsyncSession, statement: Select[tuple[ModelT]], mapper: Callable[[ModelT], DomainT]
) -> DomainT | None:
    model = await database_operation(lambda: session.scalar(statement))
    return mapper(model) if model is not None else None


class SqlAlchemyCustomerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, customer: Customer) -> None:
        self._session.add(
            SourceRegistryModel(
                tenant_id=customer.tenant_id,
                source_type=SourceType.CUSTOMER.value,
                source_id=customer.id,
            )
        )
        self._session.add(customer_to_model(customer))
        await flush(self._session)

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> Customer | None:
        return await _one_or_none(
            self._session,
            select(CustomerModel).where(
                CustomerModel.tenant_id == tenant_id, CustomerModel.id == entity_id
            ),
            customer_to_domain,
        )

    async def get_by_external_reference(
        self, *, tenant_id: UUID, external_reference: str
    ) -> Customer | None:
        return await _one_or_none(
            self._session,
            select(CustomerModel).where(
                CustomerModel.tenant_id == tenant_id,
                CustomerModel.external_reference == external_reference.strip(),
            ),
            customer_to_domain,
        )


class SqlAlchemyContractRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, contract: Contract) -> None:
        self._session.add(
            SourceRegistryModel(
                tenant_id=contract.tenant_id,
                source_type=SourceType.CONTRACT.value,
                source_id=contract.id,
            )
        )
        self._session.add(contract_to_model(contract))
        await flush(self._session)

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> Contract | None:
        return await _one_or_none(
            self._session,
            select(ContractModel).where(
                ContractModel.tenant_id == tenant_id, ContractModel.id == entity_id
            ),
            contract_to_domain,
        )

    async def list_by_customer(
        self, *, tenant_id: UUID, customer_id: UUID, limit: int, offset: int = 0
    ) -> tuple[Contract, ...]:
        validate_page(limit, offset)
        models = (
            await database_operation(
                lambda: self._session.scalars(
                    select(ContractModel)
                    .where(
                        ContractModel.tenant_id == tenant_id,
                        ContractModel.customer_id == customer_id,
                    )
                    .order_by(ContractModel.created_at, ContractModel.id)
                    .limit(limit)
                    .offset(offset)
                )
            )
        ).all()
        return tuple(contract_to_domain(model) for model in models)


class SqlAlchemySupportTicketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, ticket: SupportTicket) -> None:
        self._session.add(
            SourceRegistryModel(
                tenant_id=ticket.tenant_id,
                source_type=SourceType.SUPPORT_TICKET.value,
                source_id=ticket.id,
            )
        )
        self._session.add(support_ticket_to_model(ticket))
        await flush(self._session)

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> SupportTicket | None:
        return await _one_or_none(
            self._session,
            select(SupportTicketModel).where(
                SupportTicketModel.tenant_id == tenant_id,
                SupportTicketModel.id == entity_id,
            ),
            support_ticket_to_domain,
        )

    async def get_by_external_reference(
        self, *, tenant_id: UUID, external_reference: str
    ) -> SupportTicket | None:
        return await _one_or_none(
            self._session,
            select(SupportTicketModel).where(
                SupportTicketModel.tenant_id == tenant_id,
                SupportTicketModel.external_reference == external_reference.strip(),
            ),
            support_ticket_to_domain,
        )

    async def list_by_customer(
        self, *, tenant_id: UUID, customer_id: UUID, limit: int, offset: int = 0
    ) -> tuple[SupportTicket, ...]:
        validate_page(limit, offset)
        models = (
            await database_operation(
                lambda: self._session.scalars(
                    select(SupportTicketModel)
                    .where(
                        SupportTicketModel.tenant_id == tenant_id,
                        SupportTicketModel.customer_id == customer_id,
                    )
                    .order_by(SupportTicketModel.created_at, SupportTicketModel.id)
                    .limit(limit)
                    .offset(offset)
                )
            )
        ).all()
        return tuple(support_ticket_to_domain(model) for model in models)
