"""Tenant and user identity domain entities."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from enterprise_knowledge_domain.common import (
    require_text,
    require_type,
    require_utc,
    require_uuid,
    unique_frozenset,
)
from enterprise_knowledge_domain.exceptions import InvariantViolation


class TenantStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


def _normalize_email(value: str) -> str:
    normalized = require_text(value, "email").casefold()
    if normalized.count("@") != 1:
        raise InvariantViolation("email must contain one @ separator")
    local, domain = normalized.split("@")
    if not local or not domain or any(character.isspace() for character in normalized):
        raise InvariantViolation("email must contain non-empty local and domain parts")
    return normalized


@dataclass(frozen=True, slots=True)
class Tenant:
    id: UUID
    name: str
    status: TenantStatus
    created_at: datetime

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_type(self.status, TenantStatus, "status")
        object.__setattr__(self, "name", require_text(self.name, "name"))
        object.__setattr__(self, "created_at", require_utc(self.created_at, "created_at"))


@dataclass(frozen=True, slots=True, init=False)
class User:
    id: UUID
    tenant_id: UUID
    external_subject: str
    email: str
    display_name: str
    role_ids: frozenset[UUID]
    status: UserStatus
    created_at: datetime

    def __init__(
        self,
        *,
        id: UUID,
        tenant_id: UUID,
        external_subject: str,
        email: str,
        display_name: str,
        role_ids: Iterable[UUID],
        status: UserStatus,
        created_at: datetime,
    ) -> None:
        object.__setattr__(self, "id", require_uuid(id, "id"))
        object.__setattr__(self, "tenant_id", require_uuid(tenant_id, "tenant_id"))
        object.__setattr__(
            self, "external_subject", require_text(external_subject, "external_subject")
        )
        object.__setattr__(self, "email", _normalize_email(email))
        object.__setattr__(self, "display_name", require_text(display_name, "display_name"))
        roles = unique_frozenset(role_ids, "role_ids")
        for role_id in roles:
            require_uuid(role_id, "role_id")
        object.__setattr__(self, "role_ids", roles)
        object.__setattr__(self, "status", require_type(status, UserStatus, "status"))
        object.__setattr__(self, "created_at", require_utc(created_at, "created_at"))
