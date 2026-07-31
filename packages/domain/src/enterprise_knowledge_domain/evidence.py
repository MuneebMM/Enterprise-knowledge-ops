"""Retrieved evidence and user-facing citations."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from math import isfinite
from uuid import UUID

from enterprise_knowledge_domain.common import (
    SourceLocator,
    SourceType,
    freeze_metadata,
    require_text,
    require_type,
    require_utc,
    require_uuid,
)
from enterprise_knowledge_domain.exceptions import InvariantViolation


class EvidenceAuthorizationDecision(StrEnum):
    ALLOWED = "allowed"
    DENIED = "denied"


class CitationStatus(StrEnum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class Evidence:
    id: UUID
    tenant_id: UUID
    source_id: UUID
    source_type: SourceType
    source_version_id: UUID | None
    locator: SourceLocator
    excerpt: str | None
    structured_summary: Mapping[str, object] | None
    retrieval_score: float
    authorization_decision: EvidenceAuthorizationDecision
    authorization_metadata: Mapping[str, object]
    retrieved_at: datetime

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_uuid(self.tenant_id, "tenant_id")
        require_uuid(self.source_id, "source_id")
        require_type(self.source_type, SourceType, "source_type")
        require_type(self.locator, SourceLocator, "locator")
        require_type(
            self.authorization_decision,
            EvidenceAuthorizationDecision,
            "authorization_decision",
        )
        if self.source_version_id is not None:
            require_uuid(self.source_version_id, "source_version_id")
        if (self.excerpt is None) == (self.structured_summary is None):
            raise InvariantViolation(
                "evidence requires exactly one of excerpt or structured_summary"
            )
        if self.excerpt is not None:
            object.__setattr__(self, "excerpt", require_text(self.excerpt, "excerpt"))
        if self.structured_summary is not None:
            object.__setattr__(
                self,
                "structured_summary",
                freeze_metadata(self.structured_summary, "structured_summary"),
            )
        if isinstance(self.retrieval_score, bool) or not isfinite(self.retrieval_score):
            raise InvariantViolation("retrieval_score must be finite")
        object.__setattr__(
            self,
            "authorization_metadata",
            freeze_metadata(self.authorization_metadata, "authorization_metadata"),
        )
        object.__setattr__(self, "retrieved_at", require_utc(self.retrieved_at, "retrieved_at"))


@dataclass(frozen=True, slots=True)
class Citation:
    id: UUID
    tenant_id: UUID
    claim_id: UUID
    evidence_id: UUID
    source_label: str
    source_locator: SourceLocator
    status: CitationStatus

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_uuid(self.tenant_id, "tenant_id")
        require_uuid(self.claim_id, "claim_id")
        require_uuid(self.evidence_id, "evidence_id")
        require_type(self.source_locator, SourceLocator, "source_locator")
        require_type(self.status, CitationStatus, "status")
        object.__setattr__(self, "source_label", require_text(self.source_label, "source_label"))

    @classmethod
    def from_evidence(
        cls,
        *,
        id: UUID,
        tenant_id: UUID,
        claim_id: UUID,
        evidence: Evidence,
        source_label: str,
        source_locator: SourceLocator,
        status: CitationStatus,
    ) -> "Citation":
        """Construct a citation while validating the supplied evidence tenant."""
        tenant_id = require_uuid(tenant_id, "tenant_id")
        if evidence.tenant_id != tenant_id:
            raise InvariantViolation("evidence must belong to the citation tenant")
        return cls(
            id=id,
            tenant_id=tenant_id,
            claim_id=claim_id,
            evidence_id=evidence.id,
            source_label=source_label,
            source_locator=source_locator,
            status=status,
        )
