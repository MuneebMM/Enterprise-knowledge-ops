"""Document aggregate and immutable version invariants."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from enterprise_knowledge_domain import (
    Document,
    DocumentStatus,
    DocumentVersion,
    InvalidStateTransition,
    InvariantViolation,
    SourceClassification,
)

NOW = datetime(2026, 8, 1, tzinfo=UTC)


def version(document_id: UUID, tenant_id: UUID, number: int = 1) -> DocumentVersion:
    return DocumentVersion(
        id=uuid4(),
        document_id=document_id,
        tenant_id=tenant_id,
        version_number=number,
        content_hash=f"sha256:{number}",
        storage_key=f"documents/{number}",
        mime_type="text/plain",
        created_at=NOW,
        creator_id=uuid4(),
    )


def test_document_owns_versions_and_controls_active_version() -> None:
    document_id, tenant_id = uuid4(), uuid4()
    first = version(document_id, tenant_id)
    supplied = [first]
    document = Document(
        id=document_id,
        tenant_id=tenant_id,
        classification=SourceClassification.INTERNAL,
        created_at=NOW,
        versions=supplied,
        active_version_id=first.id,
    )
    supplied.clear()
    second = version(document_id, tenant_id, 2)
    document.add_version(second, make_active=True)

    assert document.versions == (first, second)
    assert document.active_version is second
    assert document.is_retrievable


def test_document_version_is_immutable_and_requires_content_fields() -> None:
    item = version(uuid4(), uuid4())
    attribute = "storage_key"
    with pytest.raises(FrozenInstanceError):
        setattr(item, attribute, "changed")
    with pytest.raises(InvariantViolation):
        DocumentVersion(
            id=uuid4(),
            document_id=uuid4(),
            tenant_id=uuid4(),
            version_number=0,
            content_hash="",
            storage_key="key",
            mime_type="text/plain",
            created_at=NOW,
            creator_id=uuid4(),
        )


def test_document_rejects_invalid_version_membership_and_active_id() -> None:
    document_id, tenant_id = uuid4(), uuid4()
    wrong_document = version(uuid4(), tenant_id)
    with pytest.raises(InvariantViolation, match="belong"):
        Document(
            id=document_id,
            tenant_id=tenant_id,
            classification=SourceClassification.INTERNAL,
            created_at=NOW,
            versions=[wrong_document],
            active_version_id=wrong_document.id,
        )
    owned = version(document_id, tenant_id)
    with pytest.raises(InvariantViolation, match="active_version_id"):
        Document(
            id=document_id,
            tenant_id=tenant_id,
            classification=SourceClassification.INTERNAL,
            created_at=NOW,
            versions=[owned],
            active_version_id=uuid4(),
        )


def test_document_rejects_duplicate_version_numbers() -> None:
    document_id, tenant_id = uuid4(), uuid4()
    with pytest.raises(InvariantViolation, match="numbers"):
        Document(
            id=document_id,
            tenant_id=tenant_id,
            classification=SourceClassification.INTERNAL,
            created_at=NOW,
            versions=[version(document_id, tenant_id), version(document_id, tenant_id)],
            active_version_id=uuid4(),
        )


def test_deleted_document_is_not_retrievable_or_mutable() -> None:
    document_id, tenant_id = uuid4(), uuid4()
    first = version(document_id, tenant_id)
    document = Document(
        id=document_id,
        tenant_id=tenant_id,
        classification=SourceClassification.INTERNAL,
        created_at=NOW,
        versions=[first],
        active_version_id=first.id,
    )
    document.delete()
    assert document.status is DocumentStatus.DELETED
    assert not document.is_retrievable
    assert document.id == document_id
    assert document.tenant_id == tenant_id
    assert document.created_at == NOW
    assert document.active_version_id == first.id
    with pytest.raises(InvalidStateTransition):
        _ = document.active_version
    with pytest.raises(InvalidStateTransition):
        _ = document.versions
    with pytest.raises(InvalidStateTransition):
        document.add_version(version(document_id, tenant_id, 2))
    with pytest.raises(InvalidStateTransition):
        document.activate_version(first.id)
    with pytest.raises(InvalidStateTransition):
        document.delete()
