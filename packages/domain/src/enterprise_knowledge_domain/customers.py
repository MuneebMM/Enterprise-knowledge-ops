"""Minimal tenant-owned customer records."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from enterprise_knowledge_domain.common import require_text, require_type, require_utc, require_uuid
from enterprise_knowledge_domain.exceptions import InvariantViolation


class CustomerStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


def _country_code(value: str) -> str:
    normalized = require_text(value, "country_code").upper()
    if len(normalized) != 2 or not normalized.isascii() or not normalized.isalpha():
        raise InvariantViolation("country_code must contain two ASCII letters")
    return normalized


@dataclass(frozen=True, slots=True)
class Customer:
    id: UUID
    tenant_id: UUID
    external_reference: str
    name: str
    status: CustomerStatus
    segment: str
    country_code: str
    created_at: datetime

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_uuid(self.tenant_id, "tenant_id")
        require_type(self.status, CustomerStatus, "status")
        object.__setattr__(
            self, "external_reference", require_text(self.external_reference, "external_reference")
        )
        object.__setattr__(self, "name", require_text(self.name, "name"))
        object.__setattr__(self, "segment", require_text(self.segment, "segment"))
        object.__setattr__(self, "country_code", _country_code(self.country_code))
        object.__setattr__(self, "created_at", require_utc(self.created_at, "created_at"))
