"""Immutable append-only audit records."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from enterprise_knowledge_domain.common import (
    DomainCode,
    MetadataValue,
    freeze_metadata,
    require_text,
    require_type,
    require_utc,
    require_uuid,
)


class AuditEventType(DomainCode):
    """Extensible type identifying an audited business event."""


@dataclass(frozen=True, slots=True)
class AuditEvent:
    id: UUID
    tenant_id: UUID
    event_type: AuditEventType
    actor_id: UUID | None
    subject_type: str
    subject_id: UUID
    request_correlation_id: str
    timestamp: datetime
    metadata: Mapping[str, object]

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_uuid(self.tenant_id, "tenant_id")
        require_type(self.event_type, AuditEventType, "event_type")
        if self.actor_id is not None:
            require_uuid(self.actor_id, "actor_id")
        require_uuid(self.subject_id, "subject_id")
        object.__setattr__(self, "subject_type", require_text(self.subject_type, "subject_type"))
        object.__setattr__(
            self,
            "request_correlation_id",
            require_text(self.request_correlation_id, "request_correlation_id"),
        )
        object.__setattr__(self, "timestamp", require_utc(self.timestamp, "timestamp"))
        frozen: Mapping[str, MetadataValue] = freeze_metadata(self.metadata, "metadata")
        object.__setattr__(self, "metadata", frozen)
