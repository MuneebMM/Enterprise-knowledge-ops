"""Aggregate-specific repository protocols."""

from enterprise_knowledge_application.repositories.authorization import (
    RoleRepository,
    SourceACLRepository,
)
from enterprise_knowledge_application.repositories.business_records import (
    ContractRepository,
    CustomerRepository,
    SupportTicketRepository,
)
from enterprise_knowledge_application.repositories.documents import DocumentRepository
from enterprise_knowledge_application.repositories.identity import TenantRepository, UserRepository

__all__ = [
    "ContractRepository",
    "CustomerRepository",
    "DocumentRepository",
    "RoleRepository",
    "SourceACLRepository",
    "SupportTicketRepository",
    "TenantRepository",
    "UserRepository",
]
