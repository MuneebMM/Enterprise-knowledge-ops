"""Tenant roles, permissions, and source-level access rules."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from enterprise_knowledge_domain.common import (
    RoleReference,
    SourceClassification,
    SourceType,
    UserReference,
    require_text,
    require_type,
    require_utc,
    require_uuid,
    unique_frozenset,
)
from enterprise_knowledge_domain.exceptions import InvariantViolation


class Permission(StrEnum):
    READ_DOCUMENTS = "read_documents"
    UPLOAD_DOCUMENTS = "upload_documents"
    DELETE_DOCUMENTS = "delete_documents"
    READ_CONTRACTS = "read_contracts"
    READ_CUSTOMERS = "read_customers"
    READ_SUPPORT_TICKETS = "read_support_tickets"
    VIEW_SENSITIVE_DATA = "view_sensitive_data"
    REQUEST_APPROVAL = "request_approval"
    APPROVE_SENSITIVE_ACTION = "approve_sensitive_action"
    VIEW_AUDIT_LOGS = "view_audit_logs"
    ADMINISTER_TENANT = "administer_tenant"


@dataclass(frozen=True, slots=True, init=False)
class Role:
    id: UUID
    tenant_id: UUID
    name: str
    permissions: frozenset[Permission]
    created_at: datetime

    def __init__(
        self,
        *,
        id: UUID,
        tenant_id: UUID,
        name: str,
        permissions: Iterable[Permission],
        created_at: datetime,
    ) -> None:
        object.__setattr__(self, "id", require_uuid(id, "id"))
        object.__setattr__(self, "tenant_id", require_uuid(tenant_id, "tenant_id"))
        object.__setattr__(self, "name", require_text(name, "name"))
        object.__setattr__(self, "permissions", unique_frozenset(permissions, "permissions"))
        if any(not isinstance(permission, Permission) for permission in self.permissions):
            raise InvariantViolation("permissions must contain Permission values")
        object.__setattr__(self, "created_at", require_utc(created_at, "created_at"))


@dataclass(frozen=True, slots=True, init=False)
class SourceACL:
    id: UUID
    tenant_id: UUID
    source_id: UUID
    source_type: SourceType
    classification: SourceClassification
    public_within_tenant: bool
    allowed_roles: frozenset[RoleReference]
    allowed_users: frozenset[UserReference]

    def __init__(
        self,
        *,
        id: UUID,
        tenant_id: UUID,
        source_id: UUID,
        source_type: SourceType,
        classification: SourceClassification,
        public_within_tenant: bool,
        allowed_roles: Iterable[RoleReference] = (),
        allowed_users: Iterable[UserReference] = (),
    ) -> None:
        tenant_id = require_uuid(tenant_id, "tenant_id")
        roles = unique_frozenset(allowed_roles, "allowed_roles")
        users = unique_frozenset(allowed_users, "allowed_users")
        if any(not isinstance(role, RoleReference) for role in roles):
            raise InvariantViolation("allowed_roles must contain RoleReference values")
        if any(not isinstance(user, UserReference) for user in users):
            raise InvariantViolation("allowed_users must contain UserReference values")
        if any(role.tenant_id != tenant_id for role in roles):
            raise InvariantViolation("allowed roles must belong to the ACL tenant")
        if any(user.tenant_id != tenant_id for user in users):
            raise InvariantViolation("allowed users must belong to the ACL tenant")
        object.__setattr__(self, "id", require_uuid(id, "id"))
        object.__setattr__(self, "tenant_id", tenant_id)
        object.__setattr__(self, "source_id", require_uuid(source_id, "source_id"))
        object.__setattr__(
            self, "source_type", require_type(source_type, SourceType, "source_type")
        )
        object.__setattr__(
            self,
            "classification",
            require_type(classification, SourceClassification, "classification"),
        )
        object.__setattr__(
            self,
            "public_within_tenant",
            require_type(public_within_tenant, bool, "public_within_tenant"),
        )
        object.__setattr__(self, "allowed_roles", roles)
        object.__setattr__(self, "allowed_users", users)
