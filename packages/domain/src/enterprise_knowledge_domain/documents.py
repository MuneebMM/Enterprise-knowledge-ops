"""Logical documents and immutable content versions."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from enterprise_knowledge_domain.common import (
    SourceClassification,
    require_text,
    require_type,
    require_utc,
    require_uuid,
)
from enterprise_knowledge_domain.exceptions import InvalidStateTransition, InvariantViolation


class DocumentStatus(StrEnum):
    ACTIVE = "active"
    DELETED = "deleted"


@dataclass(frozen=True, slots=True)
class DocumentVersion:
    id: UUID
    document_id: UUID
    tenant_id: UUID
    version_number: int
    content_hash: str
    storage_key: str
    mime_type: str
    created_at: datetime
    creator_id: UUID

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_uuid(self.document_id, "document_id")
        require_uuid(self.tenant_id, "tenant_id")
        require_uuid(self.creator_id, "creator_id")
        if (
            not isinstance(self.version_number, int)
            or isinstance(self.version_number, bool)
            or self.version_number <= 0
        ):
            raise InvariantViolation("version_number must be positive")
        object.__setattr__(self, "content_hash", require_text(self.content_hash, "content_hash"))
        object.__setattr__(self, "storage_key", require_text(self.storage_key, "storage_key"))
        object.__setattr__(self, "mime_type", require_text(self.mime_type, "mime_type"))
        object.__setattr__(self, "created_at", require_utc(self.created_at, "created_at"))


class Document:
    """A document aggregate that owns and activates immutable versions."""

    __slots__ = (
        "_active_version_id",
        "_classification",
        "_created_at",
        "_id",
        "_status",
        "_tenant_id",
        "_versions",
    )

    def __init__(
        self,
        *,
        id: UUID,
        tenant_id: UUID,
        classification: SourceClassification,
        created_at: datetime,
        versions: Iterable[DocumentVersion],
        active_version_id: UUID,
        status: DocumentStatus = DocumentStatus.ACTIVE,
    ) -> None:
        self._id = require_uuid(id, "id")
        self._tenant_id = require_uuid(tenant_id, "tenant_id")
        self._classification = require_type(classification, SourceClassification, "classification")
        self._created_at = require_utc(created_at, "created_at")
        copied_versions = tuple(versions)
        if not copied_versions:
            raise InvariantViolation("document must contain at least one version")
        if any(version.document_id != id for version in copied_versions):
            raise InvariantViolation("versions must belong to the document")
        if any(version.tenant_id != tenant_id for version in copied_versions):
            raise InvariantViolation("versions must belong to the document tenant")
        if len({version.id for version in copied_versions}) != len(copied_versions):
            raise InvariantViolation("version identifiers must be unique")
        if len({version.version_number for version in copied_versions}) != len(copied_versions):
            raise InvariantViolation("version numbers must be unique")
        self._versions = {version.id: version for version in copied_versions}
        self._active_version_id = require_uuid(active_version_id, "active_version_id")
        if self._active_version_id not in self._versions:
            raise InvariantViolation("active_version_id must identify an owned version")
        self._status = require_type(status, DocumentStatus, "status")

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def tenant_id(self) -> UUID:
        return self._tenant_id

    @property
    def classification(self) -> SourceClassification:
        return self._classification

    @property
    def created_at(self) -> datetime:
        return self._created_at

    @property
    def status(self) -> DocumentStatus:
        return self._status

    @property
    def active_version_id(self) -> UUID:
        return self._active_version_id

    @property
    def active_version(self) -> DocumentVersion:
        self._require_active()
        return self._versions[self._active_version_id]

    @property
    def versions(self) -> tuple[DocumentVersion, ...]:
        self._require_active()
        return tuple(sorted(self._versions.values(), key=lambda version: version.version_number))

    @property
    def is_retrievable(self) -> bool:
        return self._status is DocumentStatus.ACTIVE

    def add_version(self, version: DocumentVersion, *, make_active: bool = False) -> None:
        self._require_active()
        if version.document_id != self._id or version.tenant_id != self._tenant_id:
            raise InvariantViolation("version must belong to the document and tenant")
        if version.id in self._versions:
            raise InvariantViolation("version identifier already exists")
        if any(
            existing.version_number == version.version_number
            for existing in self._versions.values()
        ):
            raise InvariantViolation("version number already exists")
        self._versions[version.id] = version
        if make_active:
            self._active_version_id = version.id

    def activate_version(self, version_id: UUID) -> None:
        self._require_active()
        version_id = require_uuid(version_id, "version_id")
        if version_id not in self._versions:
            raise InvariantViolation("version does not belong to the document")
        self._active_version_id = version_id

    def delete(self) -> None:
        self._require_active()
        self._status = DocumentStatus.DELETED

    def _require_active(self) -> None:
        if self._status is DocumentStatus.DELETED:
            raise InvalidStateTransition("deleted documents cannot be changed")
