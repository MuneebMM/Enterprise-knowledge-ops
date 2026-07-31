"""Minimal tenant-owned support tickets."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from enterprise_knowledge_domain.common import require_text, require_type, require_utc, require_uuid
from enterprise_knowledge_domain.exceptions import InvariantViolation


class TicketStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


@dataclass(frozen=True, slots=True)
class SupportTicket:
    id: UUID
    tenant_id: UUID
    customer_id: UUID
    external_reference: str
    title: str
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_uuid(self.tenant_id, "tenant_id")
        require_uuid(self.customer_id, "customer_id")
        require_type(self.status, TicketStatus, "status")
        require_type(self.priority, TicketPriority, "priority")
        object.__setattr__(
            self, "external_reference", require_text(self.external_reference, "external_reference")
        )
        object.__setattr__(self, "title", require_text(self.title, "title"))
        created_at = require_utc(self.created_at, "created_at")
        updated_at = require_utc(self.updated_at, "updated_at")
        if updated_at < created_at:
            raise InvariantViolation("updated_at cannot precede created_at")
        object.__setattr__(self, "created_at", created_at)
        object.__setattr__(self, "updated_at", updated_at)
