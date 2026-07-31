"""SQLAlchemy aggregate repository implementations."""

from enterprise_knowledge_persistence.repositories.authorization import (
    SqlAlchemyRoleRepository,
    SqlAlchemySourceACLRepository,
)
from enterprise_knowledge_persistence.repositories.business_records import (
    SqlAlchemyContractRepository,
    SqlAlchemyCustomerRepository,
    SqlAlchemySupportTicketRepository,
)
from enterprise_knowledge_persistence.repositories.documents import SqlAlchemyDocumentRepository
from enterprise_knowledge_persistence.repositories.identity import (
    SqlAlchemyTenantRepository,
    SqlAlchemyUserRepository,
)

__all__ = [
    "SqlAlchemyContractRepository",
    "SqlAlchemyCustomerRepository",
    "SqlAlchemyDocumentRepository",
    "SqlAlchemyRoleRepository",
    "SqlAlchemySourceACLRepository",
    "SqlAlchemySupportTicketRepository",
    "SqlAlchemyTenantRepository",
    "SqlAlchemyUserRepository",
]
