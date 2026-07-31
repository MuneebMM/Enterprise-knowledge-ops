"""Explicit document aggregate mappings."""

from dataclasses import dataclass
from uuid import UUID

from enterprise_knowledge_application.exceptions import PersistenceMappingError
from enterprise_knowledge_domain import (
    Document,
    DocumentStatus,
    DocumentVersion,
    SourceClassification,
)

from enterprise_knowledge_persistence.mappers.common import mapped, require_max_length
from enterprise_knowledge_persistence.models import DocumentModel, DocumentVersionModel


@dataclass(frozen=True, slots=True)
class DocumentState:
    tenant_id: UUID
    id: UUID
    status: str
    active_version_id: UUID


@mapped("DocumentVersion to persistence")
def document_version_to_model(version: DocumentVersion) -> DocumentVersionModel:
    return DocumentVersionModel(
        id=version.id,
        tenant_id=version.tenant_id,
        document_id=version.document_id,
        version_number=version.version_number,
        content_hash=require_max_length(version.content_hash, 128, "version.content_hash"),
        storage_key=require_max_length(version.storage_key, 1024, "version.storage_key"),
        mime_type=require_max_length(version.mime_type, 255, "version.mime_type"),
        creator_id=version.creator_id,
        created_at=version.created_at,
    )


@mapped("DocumentVersion from persistence")
def document_version_to_domain(model: DocumentVersionModel) -> DocumentVersion:
    return DocumentVersion(
        id=model.id,
        tenant_id=model.tenant_id,
        document_id=model.document_id,
        version_number=model.version_number,
        content_hash=model.content_hash,
        storage_key=model.storage_key,
        mime_type=model.mime_type,
        creator_id=model.creator_id,
        created_at=model.created_at,
    )


@mapped("Document to persistence")
def document_to_models(
    document: Document,
) -> tuple[DocumentModel, tuple[DocumentVersionModel, ...]]:
    if document.status is DocumentStatus.DELETED:
        raise PersistenceMappingError("Cannot add a deleted Document with hidden versions")
    model = DocumentModel(
        id=document.id,
        tenant_id=document.tenant_id,
        status=document.status.value,
        classification=document.classification.value,
        active_version_id=document.active_version_id,
        revision=1,
        created_at=document.created_at,
    )
    return model, tuple(document_version_to_model(item) for item in document.versions)


def document_state(document: Document) -> DocumentState:
    return DocumentState(
        tenant_id=document.tenant_id,
        id=document.id,
        status=document.status.value,
        active_version_id=document.active_version_id,
    )


@mapped("Document from persistence")
def document_to_domain(
    model: DocumentModel, version_models: tuple[DocumentVersionModel, ...]
) -> Document:
    ordered = sorted(version_models, key=lambda item: item.version_number)
    return Document(
        id=model.id,
        tenant_id=model.tenant_id,
        classification=SourceClassification(model.classification),
        created_at=model.created_at,
        versions=(document_version_to_domain(item) for item in ordered),
        active_version_id=model.active_version_id,
        status=DocumentStatus(model.status),
    )
