"""SQLAlchemy Document aggregate repository with optimistic concurrency."""

from dataclasses import dataclass
from typing import cast
from uuid import UUID

from enterprise_knowledge_application.exceptions import (
    EntityNotFoundError,
    InvalidRepositoryOperationError,
    RepositoryConflictError,
)
from enterprise_knowledge_domain import Document, DocumentStatus, SourceType
from sqlalchemy import select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from enterprise_knowledge_persistence.errors import database_operation
from enterprise_knowledge_persistence.mappers.documents import (
    document_state,
    document_to_domain,
    document_to_models,
    document_version_to_model,
)
from enterprise_knowledge_persistence.models import (
    DocumentModel,
    DocumentVersionModel,
    SourceRegistryModel,
)
from enterprise_knowledge_persistence.repositories.common import flush, validate_page


@dataclass(frozen=True, slots=True)
class _LoadedDocument:
    revision: int
    status: str
    active_version_id: UUID
    version_ids: frozenset[UUID]


class SqlAlchemyDocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._loaded: dict[tuple[UUID, UUID], _LoadedDocument] = {}

    async def add(self, document: Document) -> None:
        model, versions = document_to_models(document)
        self._session.add(
            SourceRegistryModel(
                tenant_id=document.tenant_id,
                source_type=SourceType.DOCUMENT.value,
                source_id=document.id,
            )
        )
        self._session.add(model)
        self._session.add_all(versions)
        await flush(self._session)
        self._loaded[(document.tenant_id, document.id)] = _LoadedDocument(
            revision=1,
            status=document.status.value,
            active_version_id=document.active_version_id,
            version_ids=frozenset(version.id for version in versions),
        )

    async def _versions(
        self, tenant_id: UUID, document_ids: list[UUID]
    ) -> dict[UUID, tuple[DocumentVersionModel, ...]]:
        if not document_ids:
            return {}
        models = (
            await database_operation(
                lambda: self._session.scalars(
                    select(DocumentVersionModel)
                    .where(
                        DocumentVersionModel.tenant_id == tenant_id,
                        DocumentVersionModel.document_id.in_(document_ids),
                    )
                    .order_by(
                        DocumentVersionModel.document_id,
                        DocumentVersionModel.version_number,
                    )
                )
            )
        ).all()
        grouped: dict[UUID, list[DocumentVersionModel]] = {
            document_id: [] for document_id in document_ids
        }
        for model in models:
            grouped[model.document_id].append(model)
        return {document_id: tuple(items) for document_id, items in grouped.items()}

    def _remember(self, model: DocumentModel, versions: tuple[DocumentVersionModel, ...]) -> None:
        self._loaded[(model.tenant_id, model.id)] = _LoadedDocument(
            revision=model.revision,
            status=model.status,
            active_version_id=model.active_version_id,
            version_ids=frozenset(version.id for version in versions),
        )

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> Document | None:
        model = await database_operation(
            lambda: self._session.scalar(
                select(DocumentModel).where(
                    DocumentModel.tenant_id == tenant_id, DocumentModel.id == entity_id
                )
            )
        )
        if model is None:
            return None
        versions = (await self._versions(tenant_id, [entity_id]))[entity_id]
        self._remember(model, versions)
        return document_to_domain(model, versions)

    async def list(self, *, tenant_id: UUID, limit: int, offset: int = 0) -> tuple[Document, ...]:
        validate_page(limit, offset)
        models = (
            await database_operation(
                lambda: self._session.scalars(
                    select(DocumentModel)
                    .where(DocumentModel.tenant_id == tenant_id)
                    .order_by(DocumentModel.created_at, DocumentModel.id)
                    .limit(limit)
                    .offset(offset)
                )
            )
        ).all()
        grouped = await self._versions(tenant_id, [model.id for model in models])
        result: list[Document] = []
        for model in models:
            versions = grouped[model.id]
            self._remember(model, versions)
            result.append(document_to_domain(model, versions))
        return tuple(result)

    async def save(self, document: Document) -> None:
        key = (document.tenant_id, document.id)
        loaded = self._loaded.get(key)
        if loaded is None:
            raise InvalidRepositoryOperationError(
                "Document must be loaded by this repository before save"
            )
        state = document_state(document)
        new_version_models: tuple[DocumentVersionModel, ...] = ()
        if document.status is DocumentStatus.ACTIVE:
            new_version_models = tuple(
                document_version_to_model(version)
                for version in document.versions
                if version.id not in loaded.version_ids
            )
        new_ids = frozenset(model.id for model in new_version_models)
        changed = (
            state.status != loaded.status
            or state.active_version_id != loaded.active_version_id
            or bool(new_ids)
        )
        if not changed:
            return
        result = await database_operation(
            lambda: self._session.execute(
                update(DocumentModel)
                .where(
                    DocumentModel.tenant_id == document.tenant_id,
                    DocumentModel.id == document.id,
                    DocumentModel.revision == loaded.revision,
                )
                .values(
                    status=state.status,
                    active_version_id=state.active_version_id,
                    revision=loaded.revision + 1,
                )
            )
        )
        if cast(CursorResult[object], result).rowcount == 0:
            existing = await database_operation(
                lambda: self._session.scalar(
                    select(DocumentModel.id).where(
                        DocumentModel.tenant_id == document.tenant_id,
                        DocumentModel.id == document.id,
                    )
                )
            )
            if existing is None:
                raise EntityNotFoundError("Document not found")
            raise RepositoryConflictError("Document was modified by another transaction")
        self._session.add_all(new_version_models)
        await flush(self._session)
        self._loaded[key] = _LoadedDocument(
            revision=loaded.revision + 1,
            status=state.status,
            active_version_id=state.active_version_id,
            version_ids=loaded.version_ids | new_ids,
        )
