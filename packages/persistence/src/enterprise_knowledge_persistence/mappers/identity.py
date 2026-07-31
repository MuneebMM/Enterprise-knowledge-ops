"""Explicit identity mappings."""

from collections.abc import Iterable
from uuid import UUID

from enterprise_knowledge_domain import Tenant, TenantStatus, User, UserStatus

from enterprise_knowledge_persistence.mappers.common import mapped, require_max_length
from enterprise_knowledge_persistence.models import TenantModel, UserModel


def normalize_name(value: str) -> str:
    return value.casefold()


@mapped("Tenant to persistence")
def tenant_to_model(tenant: Tenant) -> TenantModel:
    return TenantModel(
        id=tenant.id,
        name=require_max_length(tenant.name, 200, "tenant.name"),
        normalized_name=require_max_length(normalize_name(tenant.name), 200, "tenant.name"),
        status=tenant.status.value,
        created_at=tenant.created_at,
    )


@mapped("Tenant from persistence")
def tenant_to_domain(model: TenantModel) -> Tenant:
    return Tenant(
        id=model.id,
        name=model.name,
        status=TenantStatus(model.status),
        created_at=model.created_at,
    )


@mapped("User to persistence")
def user_to_model(user: User) -> UserModel:
    return UserModel(
        id=user.id,
        tenant_id=user.tenant_id,
        external_subject=require_max_length(user.external_subject, 512, "user.external_subject"),
        email=require_max_length(user.email, 320, "user.email"),
        display_name=require_max_length(user.display_name, 200, "user.display_name"),
        status=user.status.value,
        created_at=user.created_at,
    )


@mapped("User from persistence")
def user_to_domain(model: UserModel, role_ids: Iterable[UUID]) -> User:
    return User(
        id=model.id,
        tenant_id=model.tenant_id,
        external_subject=model.external_subject,
        email=model.email,
        display_name=model.display_name,
        role_ids=role_ids,
        status=UserStatus(model.status),
        created_at=model.created_at,
    )
