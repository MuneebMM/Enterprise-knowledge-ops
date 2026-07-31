"""Tenant-owned customer contracts."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from enterprise_knowledge_domain.common import require_text, require_type, require_utc, require_uuid
from enterprise_knowledge_domain.exceptions import InvariantViolation


class ContractStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    EXPIRED = "expired"
    TERMINATED = "terminated"


@dataclass(frozen=True, slots=True)
class Contract:
    id: UUID
    tenant_id: UUID
    customer_id: UUID
    reference: str
    status: ContractStatus
    effective_date: date
    expiration_date: date
    document_id: UUID
    created_at: datetime

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_uuid(self.tenant_id, "tenant_id")
        require_uuid(self.customer_id, "customer_id")
        require_uuid(self.document_id, "document_id")
        require_type(self.status, ContractStatus, "status")
        if (
            not isinstance(self.effective_date, date)
            or isinstance(self.effective_date, datetime)
            or not isinstance(self.expiration_date, date)
            or isinstance(self.expiration_date, datetime)
        ):
            raise InvariantViolation("contract dates must be date values")
        object.__setattr__(self, "reference", require_text(self.reference, "reference"))
        if self.expiration_date < self.effective_date:
            raise InvariantViolation("expiration_date cannot precede effective_date")
        object.__setattr__(self, "created_at", require_utc(self.created_at, "created_at"))
