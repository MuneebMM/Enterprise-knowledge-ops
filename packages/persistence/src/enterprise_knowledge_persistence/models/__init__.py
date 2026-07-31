"""Complete persistence metadata."""

from enterprise_knowledge_persistence.models.authorization import (
    RoleModel,
    RolePermissionModel,
    SourceACLModel,
    SourceACLRoleModel,
    SourceACLUserModel,
    SourceRegistryModel,
    UserRoleModel,
)
from enterprise_knowledge_persistence.models.base import Base
from enterprise_knowledge_persistence.models.business_records import (
    ContractModel,
    CustomerModel,
    SupportTicketModel,
)
from enterprise_knowledge_persistence.models.documents import DocumentModel, DocumentVersionModel
from enterprise_knowledge_persistence.models.identity import TenantModel, UserModel

__all__ = [
    "Base",
    "ContractModel",
    "CustomerModel",
    "DocumentModel",
    "DocumentVersionModel",
    "RoleModel",
    "RolePermissionModel",
    "SourceACLModel",
    "SourceACLRoleModel",
    "SourceACLUserModel",
    "SourceRegistryModel",
    "SupportTicketModel",
    "TenantModel",
    "UserModel",
    "UserRoleModel",
]
