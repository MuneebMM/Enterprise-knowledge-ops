"""Round-trip and failure behavior for explicit persistence mappings."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from enterprise_knowledge_application import PersistenceMappingError
from enterprise_knowledge_domain import (
    Contract,
    ContractStatus,
    Customer,
    CustomerStatus,
    Document,
    DocumentVersion,
    Permission,
    Role,
    SourceClassification,
    SupportTicket,
    Tenant,
    TenantStatus,
    TicketPriority,
    TicketStatus,
    User,
    UserStatus,
)
from enterprise_knowledge_persistence.mappers.authorization import role_to_domain, role_to_model
from enterprise_knowledge_persistence.mappers.business_records import (
    contract_to_domain,
    contract_to_model,
    customer_to_domain,
    customer_to_model,
    support_ticket_to_domain,
    support_ticket_to_model,
)
from enterprise_knowledge_persistence.mappers.documents import (
    document_to_domain,
    document_to_models,
)
from enterprise_knowledge_persistence.mappers.identity import (
    tenant_to_domain,
    tenant_to_model,
    user_to_domain,
    user_to_model,
)

NOW = datetime(2026, 8, 1, tzinfo=UTC)


def test_identity_and_role_round_trip() -> None:
    tenant = Tenant(id=uuid4(), name="Acme", status=TenantStatus.ACTIVE, created_at=NOW)
    role = Role(
        id=uuid4(),
        tenant_id=tenant.id,
        name="Reader",
        permissions=[Permission.READ_DOCUMENTS],
        created_at=NOW,
    )
    user = User(
        id=uuid4(),
        tenant_id=tenant.id,
        external_subject="oidc|1",
        email="person@example.com",
        display_name="Person",
        role_ids=[role.id],
        status=UserStatus.ACTIVE,
        created_at=NOW,
    )

    assert tenant_to_domain(tenant_to_model(tenant)) == tenant
    assert role_to_domain(role_to_model(role), [Permission.READ_DOCUMENTS.value]) == role
    assert user_to_domain(user_to_model(user), [role.id]) == user


def test_document_round_trip_preserves_order_and_active_version() -> None:
    tenant_id, document_id, creator_id = uuid4(), uuid4(), uuid4()
    second = DocumentVersion(
        id=uuid4(),
        tenant_id=tenant_id,
        document_id=document_id,
        version_number=2,
        content_hash="sha256:2",
        storage_key="documents/2",
        mime_type="text/plain",
        creator_id=creator_id,
        created_at=NOW,
    )
    first = DocumentVersion(
        id=uuid4(),
        tenant_id=tenant_id,
        document_id=document_id,
        version_number=1,
        content_hash="sha256:1",
        storage_key="documents/1",
        mime_type="text/plain",
        creator_id=creator_id,
        created_at=NOW,
    )
    document = Document(
        id=document_id,
        tenant_id=tenant_id,
        classification=SourceClassification.INTERNAL,
        created_at=NOW,
        versions=[second, first],
        active_version_id=second.id,
    )

    model, versions = document_to_models(document)
    restored = document_to_domain(model, tuple(reversed(versions)))

    assert restored.versions == (first, second)
    assert restored.active_version_id == second.id


def test_business_records_round_trip() -> None:
    tenant_id, customer_id, document_id = uuid4(), uuid4(), uuid4()
    customer = Customer(
        id=customer_id,
        tenant_id=tenant_id,
        external_reference="crm-1",
        name="Acme",
        status=CustomerStatus.ACTIVE,
        segment="Enterprise",
        country_code="GB",
        created_at=NOW,
    )
    contract = Contract(
        id=uuid4(),
        tenant_id=tenant_id,
        customer_id=customer_id,
        document_id=document_id,
        reference="contract-1",
        status=ContractStatus.ACTIVE,
        effective_date=date(2026, 1, 1),
        expiration_date=date(2026, 12, 31),
        created_at=NOW,
    )
    ticket = SupportTicket(
        id=uuid4(),
        tenant_id=tenant_id,
        customer_id=customer_id,
        external_reference="ticket-1",
        title="Issue",
        status=TicketStatus.OPEN,
        priority=TicketPriority.HIGH,
        created_at=NOW,
        updated_at=NOW,
    )

    assert customer_to_domain(customer_to_model(customer)) == customer
    assert contract_to_domain(contract_to_model(contract)) == contract
    assert support_ticket_to_domain(support_ticket_to_model(ticket)) == ticket


def test_invalid_persistence_enum_is_mapping_error() -> None:
    model = tenant_to_model(
        Tenant(id=uuid4(), name="Acme", status=TenantStatus.ACTIVE, created_at=NOW)
    )
    model.status = "unknown"

    with pytest.raises(PersistenceMappingError, match="Tenant"):
        tenant_to_domain(model)
