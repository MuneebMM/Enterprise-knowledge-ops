"""Customer, contract, and support-ticket invariants."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from enterprise_knowledge_domain import (
    Contract,
    ContractStatus,
    Customer,
    CustomerStatus,
    InvariantViolation,
    SupportTicket,
    TicketPriority,
    TicketStatus,
)

NOW = datetime(2026, 8, 1, tzinfo=UTC)


def test_customer_is_minimal_and_normalizes_country() -> None:
    customer = Customer(
        id=uuid4(),
        tenant_id=uuid4(),
        external_reference=" crm-1 ",
        name=" Acme ",
        status=CustomerStatus.ACTIVE,
        segment=" Enterprise ",
        country_code="gb",
        created_at=NOW,
    )
    assert customer.external_reference == "crm-1"
    assert customer.country_code == "GB"


@pytest.mark.parametrize("country_code", ["", "USA", "1A", "éa"])
def test_customer_rejects_invalid_country_code(country_code: str) -> None:
    with pytest.raises(InvariantViolation):
        Customer(
            id=uuid4(),
            tenant_id=uuid4(),
            external_reference="crm-1",
            name="Acme",
            status=CustomerStatus.ACTIVE,
            segment="Enterprise",
            country_code=country_code,
            created_at=NOW,
        )


def test_contract_requires_ordered_dates_and_link_identifiers() -> None:
    contract = Contract(
        id=uuid4(),
        tenant_id=uuid4(),
        customer_id=uuid4(),
        reference="contract-1",
        status=ContractStatus.ACTIVE,
        effective_date=date(2026, 1, 1),
        expiration_date=date(2026, 12, 31),
        document_id=uuid4(),
        created_at=NOW,
    )
    assert contract.expiration_date >= contract.effective_date
    with pytest.raises(InvariantViolation, match="cannot precede"):
        Contract(
            id=uuid4(),
            tenant_id=uuid4(),
            customer_id=uuid4(),
            reference="contract-2",
            status=ContractStatus.DRAFT,
            effective_date=date(2026, 2, 1),
            expiration_date=date(2026, 1, 31),
            document_id=uuid4(),
            created_at=NOW,
        )


def test_contract_rejects_datetimes_for_calendar_dates() -> None:
    with pytest.raises(InvariantViolation, match="date values"):
        Contract(
            id=uuid4(),
            tenant_id=uuid4(),
            customer_id=uuid4(),
            reference="contract-1",
            status=ContractStatus.ACTIVE,
            effective_date=NOW,
            expiration_date=date(2026, 12, 31),
            document_id=uuid4(),
            created_at=NOW,
        )


def test_ticket_uses_explicit_state_and_ordered_utc_timestamps() -> None:
    ticket = SupportTicket(
        id=uuid4(),
        tenant_id=uuid4(),
        customer_id=uuid4(),
        external_reference="ticket-1",
        title="Service unavailable",
        status=TicketStatus.IN_PROGRESS,
        priority=TicketPriority.URGENT,
        created_at=NOW,
        updated_at=NOW + timedelta(minutes=1),
    )
    assert ticket.status is TicketStatus.IN_PROGRESS
    assert ticket.priority is TicketPriority.URGENT
    with pytest.raises(InvariantViolation, match="cannot precede"):
        SupportTicket(
            id=uuid4(),
            tenant_id=uuid4(),
            customer_id=uuid4(),
            external_reference="ticket-2",
            title="Issue",
            status=TicketStatus.OPEN,
            priority=TicketPriority.LOW,
            created_at=NOW,
            updated_at=NOW - timedelta(seconds=1),
        )


def test_domain_timestamps_reject_naive_values() -> None:
    with pytest.raises(InvariantViolation, match="timezone-aware"):
        SupportTicket(
            id=uuid4(),
            tenant_id=uuid4(),
            customer_id=uuid4(),
            external_reference="ticket-3",
            title="Issue",
            status=TicketStatus.OPEN,
            priority=TicketPriority.MEDIUM,
            created_at=datetime(2026, 8, 1),
            updated_at=NOW,
        )
