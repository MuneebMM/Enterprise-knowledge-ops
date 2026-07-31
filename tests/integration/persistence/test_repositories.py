"""PostgreSQL repository, tenant-safety, and transaction behavior."""

from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest
from enterprise_knowledge_application import RepositoryConflictError, RepositoryConstraintError
from enterprise_knowledge_domain import (
    Contract,
    ContractStatus,
    Customer,
    CustomerStatus,
    Document,
    DocumentVersion,
    Permission,
    Role,
    RoleReference,
    SourceACL,
    SourceClassification,
    SourceType,
    SupportTicket,
    Tenant,
    TenantStatus,
    TicketPriority,
    TicketStatus,
    User,
    UserReference,
    UserStatus,
)
from enterprise_knowledge_persistence.models import UserRoleModel
from enterprise_knowledge_persistence.unit_of_work import SqlAlchemyUnitOfWork
from sqlalchemy import func, select

pytestmark = pytest.mark.integration
NOW = datetime(2026, 8, 1, tzinfo=UTC)


def tenant(name: str) -> Tenant:
    return Tenant(id=uuid4(), name=name, status=TenantStatus.ACTIVE, created_at=NOW)


def role(tenant_id: UUID, name: str = "Reader") -> Role:
    return Role(
        id=uuid4(),
        tenant_id=tenant_id,
        name=name,
        permissions=[Permission.READ_DOCUMENTS],
        created_at=NOW,
    )


def user(tenant_id: UUID, role_id: UUID | None = None) -> User:
    return User(
        id=uuid4(),
        tenant_id=tenant_id,
        external_subject=f"oidc|{uuid4()}",
        email=f"{uuid4()}@example.com",
        display_name="Test User",
        role_ids=() if role_id is None else (role_id,),
        status=UserStatus.ACTIVE,
        created_at=NOW,
    )


def document(tenant_id: UUID, creator_id: UUID) -> Document:
    document_id = uuid4()
    version = DocumentVersion(
        id=uuid4(),
        tenant_id=tenant_id,
        document_id=document_id,
        version_number=1,
        content_hash="sha256:1",
        storage_key=f"documents/{document_id}/1",
        mime_type="text/plain",
        creator_id=creator_id,
        created_at=NOW,
    )
    return Document(
        id=document_id,
        tenant_id=tenant_id,
        classification=SourceClassification.INTERNAL,
        created_at=NOW,
        versions=[version],
        active_version_id=version.id,
    )


async def test_add_and_retrieve_all_in_scope_aggregates(
    postgres_harness: Any,
) -> None:
    owner = tenant("Acme")
    reader = role(owner.id)
    person = user(owner.id, reader.id)
    item = document(owner.id, person.id)
    customer = Customer(
        id=uuid4(),
        tenant_id=owner.id,
        external_reference="crm-1",
        name="Acme Customer",
        status=CustomerStatus.ACTIVE,
        segment="Enterprise",
        country_code="GB",
        created_at=NOW,
    )
    contract = Contract(
        id=uuid4(),
        tenant_id=owner.id,
        customer_id=customer.id,
        document_id=item.id,
        reference="contract-1",
        status=ContractStatus.ACTIVE,
        effective_date=date(2026, 1, 1),
        expiration_date=date(2026, 12, 31),
        created_at=NOW,
    )
    ticket = SupportTicket(
        id=uuid4(),
        tenant_id=owner.id,
        customer_id=customer.id,
        external_reference="ticket-1",
        title="Service unavailable",
        status=TicketStatus.OPEN,
        priority=TicketPriority.HIGH,
        created_at=NOW,
        updated_at=NOW,
    )
    acl = SourceACL(
        id=uuid4(),
        tenant_id=owner.id,
        source_id=item.id,
        source_type=SourceType.DOCUMENT,
        classification=SourceClassification.CONFIDENTIAL,
        public_within_tenant=False,
        allowed_roles=[RoleReference(owner.id, reader.id)],
        allowed_users=[UserReference(owner.id, person.id)],
    )

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        await unit.tenants.add(owner)
        await unit.roles.add(reader)
        await unit.users.add(person)
        await unit.documents.add(item)
        await unit.customers.add(customer)
        await unit.contracts.add(contract)
        await unit.support_tickets.add(ticket)
        await unit.source_acls.add(acl)
        await unit.commit()

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        assert await unit.tenants.get_by_name("ACME") == owner
        assert await unit.roles.get_by_id(tenant_id=owner.id, entity_id=reader.id) == reader
        assert await unit.users.get_by_id(tenant_id=owner.id, entity_id=person.id) == person
        restored = await unit.documents.get_by_id(tenant_id=owner.id, entity_id=item.id)
        assert restored is not None
        assert restored.versions == item.versions
        assert restored.active_version_id == item.active_version_id
        assert await unit.customers.get_by_id(tenant_id=owner.id, entity_id=customer.id) == customer
        assert await unit.contracts.get_by_id(tenant_id=owner.id, entity_id=contract.id) == contract
        assert (
            await unit.support_tickets.get_by_id(tenant_id=owner.id, entity_id=ticket.id) == ticket
        )
        assert (
            await unit.source_acls.get_for_source(
                tenant_id=owner.id, source_type=SourceType.DOCUMENT, source_id=item.id
            )
            == acl
        )


async def test_new_user_with_role_assignments_commits_atomically(
    postgres_harness: Any,
) -> None:
    owner = tenant("Role Assignment")
    assigned_role = role(owner.id)
    person = user(owner.id, assigned_role.id)

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        await unit.tenants.add(owner)
        await unit.roles.add(assigned_role)
        await unit.users.add(person)
        await unit.commit()

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        assert await unit.users.get_by_id(tenant_id=owner.id, entity_id=person.id) == person

    rolled_back_person = user(owner.id, assigned_role.id)
    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        await unit.users.add(rolled_back_person)

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        assert (
            await unit.users.get_by_id(tenant_id=owner.id, entity_id=rolled_back_person.id) is None
        )
    async with postgres_harness.engine.connect() as connection:
        assignment_count = await connection.scalar(
            select(func.count())
            .select_from(UserRoleModel)
            .where(UserRoleModel.user_id == rolled_back_person.id)
        )
        assert assignment_count == 0


async def test_cross_tenant_reads_are_not_visible(postgres_harness: Any) -> None:
    first, second = tenant("First"), tenant("Second")
    customer = Customer(
        id=uuid4(),
        tenant_id=first.id,
        external_reference="crm-1",
        name="Customer",
        status=CustomerStatus.ACTIVE,
        segment="Enterprise",
        country_code="US",
        created_at=NOW,
    )
    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        await unit.tenants.add(first)
        await unit.tenants.add(second)
        await unit.customers.add(customer)
        await unit.commit()

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        assert await unit.customers.get_by_id(tenant_id=second.id, entity_id=customer.id) is None
        assert (
            await unit.customers.get_by_external_reference(
                tenant_id=second.id, external_reference=customer.external_reference
            )
            is None
        )


async def test_unique_tenant_name_is_translated_to_conflict(postgres_harness: Any) -> None:
    first = tenant("Acme")
    duplicate = tenant("ACME")
    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        await unit.tenants.add(first)
        await unit.commit()

    with pytest.raises(RepositoryConflictError):
        async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
            await unit.tenants.add(duplicate)


async def test_cross_tenant_relationship_is_rejected(postgres_harness: Any) -> None:
    first, second = tenant("First"), tenant("Second")
    first_customer = Customer(
        id=uuid4(),
        tenant_id=first.id,
        external_reference="crm-1",
        name="Customer",
        status=CustomerStatus.ACTIVE,
        segment="Enterprise",
        country_code="US",
        created_at=NOW,
    )
    second_user = user(second.id)
    second_document = document(second.id, second_user.id)
    invalid = Contract(
        id=uuid4(),
        tenant_id=second.id,
        customer_id=first_customer.id,
        document_id=second_document.id,
        reference="cross-tenant",
        status=ContractStatus.ACTIVE,
        effective_date=date(2026, 1, 1),
        expiration_date=date(2026, 12, 31),
        created_at=NOW,
    )
    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        await unit.tenants.add(first)
        await unit.tenants.add(second)
        await unit.customers.add(first_customer)
        await unit.users.add(second_user)
        await unit.documents.add(second_document)
        await unit.commit()

    with pytest.raises(RepositoryConstraintError):
        async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
            await unit.contracts.add(invalid)


async def test_rollback_and_shared_transaction_visibility(
    postgres_harness: Any,
) -> None:
    rolled_back = tenant("Rolled Back")
    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        await unit.tenants.add(rolled_back)

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        assert await unit.tenants.get_by_id(rolled_back.id) is None
        committed = tenant("Committed")
        await unit.tenants.add(committed)
        assert await unit.tenants.get_by_id(committed.id) == committed
        await unit.commit()

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        assert await unit.tenants.get_by_id(committed.id) == committed


async def test_stale_document_write_is_rejected(postgres_harness: Any) -> None:
    owner = tenant("Concurrency")
    creator = user(owner.id)
    original = document(owner.id, creator.id)
    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as unit:
        await unit.tenants.add(owner)
        await unit.users.add(creator)
        await unit.documents.add(original)
        await unit.commit()

    async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as first:
        async with SqlAlchemyUnitOfWork(postgres_harness.sessions) as second:
            first_copy = await first.documents.get_by_id(tenant_id=owner.id, entity_id=original.id)
            second_copy = await second.documents.get_by_id(
                tenant_id=owner.id, entity_id=original.id
            )
            assert first_copy is not None and second_copy is not None
            first_copy.delete()
            second_copy.delete()
            await first.documents.save(first_copy)
            await first.commit()
            with pytest.raises(RepositoryConflictError):
                await second.documents.save(second_copy)
