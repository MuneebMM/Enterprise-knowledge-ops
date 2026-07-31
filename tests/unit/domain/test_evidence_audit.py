"""Evidence, citation, and immutable audit invariants."""

from collections.abc import Mapping
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from math import inf, nan
from typing import cast
from uuid import UUID, uuid4

import pytest
from enterprise_knowledge_domain import (
    AuditEvent,
    AuditEventType,
    Citation,
    CitationStatus,
    Evidence,
    EvidenceAuthorizationDecision,
    InvariantViolation,
    SourceLocator,
    SourceType,
)

NOW = datetime(2026, 8, 1, tzinfo=UTC)


def evidence(
    *,
    tenant_id: UUID | None = None,
    excerpt: str | None = "Supported statement",
    structured_summary: Mapping[str, object] | None = None,
    retrieval_score: float = 0.75,
    authorization_metadata: Mapping[str, object] | None = None,
) -> Evidence:
    return Evidence(
        id=uuid4(),
        tenant_id=tenant_id or uuid4(),
        source_id=uuid4(),
        source_type=SourceType.DOCUMENT,
        source_version_id=uuid4(),
        locator=SourceLocator("page:4"),
        excerpt=excerpt,
        structured_summary=structured_summary,
        retrieval_score=retrieval_score,
        authorization_decision=EvidenceAuthorizationDecision.ALLOWED,
        authorization_metadata=authorization_metadata or {"policy": {"roles": ["reader"]}},
        retrieved_at=NOW,
    )


def test_evidence_defensively_freezes_authorization_metadata() -> None:
    roles = ["reader"]
    item = evidence(authorization_metadata={"policy": {"roles": roles}})
    roles.append("administrator")
    policy = item.authorization_metadata["policy"]
    assert isinstance(policy, Mapping)
    assert policy["roles"] == ("reader",)


@pytest.mark.parametrize("score", [nan, inf, -inf])
def test_evidence_rejects_non_finite_retrieval_scores(score: float) -> None:
    with pytest.raises(InvariantViolation, match="finite"):
        evidence(retrieval_score=score)


def test_evidence_requires_exactly_one_content_representation() -> None:
    with pytest.raises(InvariantViolation, match="exactly one"):
        evidence(excerpt=None, structured_summary=None)
    with pytest.raises(InvariantViolation, match="exactly one"):
        evidence(excerpt="text", structured_summary={"fact": "value"})


def test_citation_references_one_evidence_and_distinguishes_status() -> None:
    tenant_id = uuid4()
    evidence_id = uuid4()
    verified = Citation(
        id=uuid4(),
        tenant_id=tenant_id,
        claim_id=uuid4(),
        evidence_id=evidence_id,
        source_label="Contract",
        source_locator=SourceLocator("section:2"),
        status=CitationStatus.VERIFIED,
    )
    unsupported = Citation(
        id=uuid4(),
        tenant_id=tenant_id,
        claim_id=uuid4(),
        evidence_id=evidence_id,
        source_label="Contract",
        source_locator=SourceLocator("section:2"),
        status=CitationStatus.UNSUPPORTED,
    )
    assert verified.evidence_id == evidence_id
    assert verified.tenant_id == tenant_id
    assert verified.status is not unsupported.status


def test_citation_factory_accepts_same_tenant_evidence() -> None:
    tenant_id = uuid4()
    item = evidence(tenant_id=tenant_id)

    citation = Citation.from_evidence(
        id=uuid4(),
        tenant_id=tenant_id,
        claim_id=uuid4(),
        evidence=item,
        source_label="Document",
        source_locator=item.locator,
        status=CitationStatus.UNVERIFIED,
    )

    assert citation.tenant_id == tenant_id
    assert citation.evidence_id == item.id


def test_citation_factory_rejects_cross_tenant_evidence() -> None:
    item = evidence(tenant_id=uuid4())

    with pytest.raises(InvariantViolation, match="citation tenant"):
        Citation.from_evidence(
            id=uuid4(),
            tenant_id=uuid4(),
            claim_id=uuid4(),
            evidence=item,
            source_label="Document",
            source_locator=item.locator,
            status=CitationStatus.UNVERIFIED,
        )


def test_audit_event_defensively_freezes_nested_metadata() -> None:
    tags = ["sensitive"]
    event = AuditEvent(
        id=uuid4(),
        tenant_id=uuid4(),
        event_type=AuditEventType("document.viewed"),
        actor_id=None,
        subject_type="document",
        subject_id=uuid4(),
        request_correlation_id="request-123",
        timestamp=NOW,
        metadata={"details": {"tags": tags}},
    )
    tags.append("changed")
    details = event.metadata["details"]
    assert isinstance(details, Mapping)
    assert details["tags"] == ("sensitive",)
    with pytest.raises(TypeError):
        cast(dict[str, object], event.metadata)["new"] = "value"
    attribute = "subject_type"
    with pytest.raises(FrozenInstanceError):
        setattr(event, attribute, "changed")
