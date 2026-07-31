"""Explicit business-record mappings."""

from enterprise_knowledge_domain import (
    Contract,
    ContractStatus,
    Customer,
    CustomerStatus,
    SupportTicket,
    TicketPriority,
    TicketStatus,
)

from enterprise_knowledge_persistence.mappers.common import mapped, require_max_length
from enterprise_knowledge_persistence.models import ContractModel, CustomerModel, SupportTicketModel


@mapped("Customer to persistence")
def customer_to_model(item: Customer) -> CustomerModel:
    return CustomerModel(
        id=item.id,
        tenant_id=item.tenant_id,
        external_reference=require_max_length(item.external_reference, 255, "customer.reference"),
        name=require_max_length(item.name, 255, "customer.name"),
        status=item.status.value,
        segment=require_max_length(item.segment, 100, "customer.segment"),
        country_code=item.country_code,
        created_at=item.created_at,
    )


@mapped("Customer from persistence")
def customer_to_domain(model: CustomerModel) -> Customer:
    return Customer(
        id=model.id,
        tenant_id=model.tenant_id,
        external_reference=model.external_reference,
        name=model.name,
        status=CustomerStatus(model.status),
        segment=model.segment,
        country_code=model.country_code,
        created_at=model.created_at,
    )


@mapped("Contract to persistence")
def contract_to_model(item: Contract) -> ContractModel:
    return ContractModel(
        id=item.id,
        tenant_id=item.tenant_id,
        customer_id=item.customer_id,
        document_id=item.document_id,
        reference=require_max_length(item.reference, 255, "contract.reference"),
        status=item.status.value,
        effective_date=item.effective_date,
        expiration_date=item.expiration_date,
        created_at=item.created_at,
    )


@mapped("Contract from persistence")
def contract_to_domain(model: ContractModel) -> Contract:
    return Contract(
        id=model.id,
        tenant_id=model.tenant_id,
        customer_id=model.customer_id,
        document_id=model.document_id,
        reference=model.reference,
        status=ContractStatus(model.status),
        effective_date=model.effective_date,
        expiration_date=model.expiration_date,
        created_at=model.created_at,
    )


@mapped("SupportTicket to persistence")
def support_ticket_to_model(item: SupportTicket) -> SupportTicketModel:
    return SupportTicketModel(
        id=item.id,
        tenant_id=item.tenant_id,
        customer_id=item.customer_id,
        external_reference=require_max_length(item.external_reference, 255, "ticket.reference"),
        title=require_max_length(item.title, 500, "ticket.title"),
        status=item.status.value,
        priority=item.priority.value,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


@mapped("SupportTicket from persistence")
def support_ticket_to_domain(model: SupportTicketModel) -> SupportTicket:
    return SupportTicket(
        id=model.id,
        tenant_id=model.tenant_id,
        customer_id=model.customer_id,
        external_reference=model.external_reference,
        title=model.title,
        status=TicketStatus(model.status),
        priority=TicketPriority(model.priority),
        created_at=model.created_at,
        updated_at=model.updated_at,
    )
