"""Explicit authorization mappings."""

from collections.abc import Iterable
from uuid import UUID

from enterprise_knowledge_domain import (
    Permission,
    Role,
    RoleReference,
    SourceACL,
    SourceClassification,
    SourceType,
    UserReference,
)

from enterprise_knowledge_persistence.mappers.common import mapped, require_max_length
from enterprise_knowledge_persistence.mappers.identity import normalize_name
from enterprise_knowledge_persistence.models import RoleModel, SourceACLModel


@mapped("Role to persistence")
def role_to_model(role: Role) -> RoleModel:
    return RoleModel(
        id=role.id,
        tenant_id=role.tenant_id,
        name=require_max_length(role.name, 200, "role.name"),
        normalized_name=require_max_length(normalize_name(role.name), 200, "role.name"),
        created_at=role.created_at,
    )


@mapped("Role from persistence")
def role_to_domain(model: RoleModel, permission_values: Iterable[str]) -> Role:
    return Role(
        id=model.id,
        tenant_id=model.tenant_id,
        name=model.name,
        permissions=(Permission(value) for value in permission_values),
        created_at=model.created_at,
    )


@mapped("SourceACL to persistence")
def source_acl_to_model(acl: SourceACL) -> SourceACLModel:
    return SourceACLModel(
        id=acl.id,
        tenant_id=acl.tenant_id,
        source_id=acl.source_id,
        source_type=acl.source_type.value,
        classification=acl.classification.value,
        public_within_tenant=acl.public_within_tenant,
    )


@mapped("SourceACL from persistence")
def source_acl_to_domain(
    model: SourceACLModel,
    role_ids: Iterable[UUID],
    user_ids: Iterable[UUID],
) -> SourceACL:
    return SourceACL(
        id=model.id,
        tenant_id=model.tenant_id,
        source_id=model.source_id,
        source_type=SourceType(model.source_type),
        classification=SourceClassification(model.classification),
        public_within_tenant=model.public_within_tenant,
        allowed_roles=(
            RoleReference(tenant_id=model.tenant_id, role_id=role_id) for role_id in role_ids
        ),
        allowed_users=(
            UserReference(tenant_id=model.tenant_id, user_id=user_id) for user_id in user_ids
        ),
    )
