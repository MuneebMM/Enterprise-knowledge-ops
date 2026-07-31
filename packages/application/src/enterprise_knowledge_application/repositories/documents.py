"""Document aggregate repository port."""

from typing import Protocol
from uuid import UUID

from enterprise_knowledge_domain import Document


class DocumentRepository(Protocol):
    async def add(self, document: Document) -> None: ...

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> Document | None: ...

    async def list(
        self, *, tenant_id: UUID, limit: int, offset: int = 0
    ) -> tuple[Document, ...]: ...

    async def save(self, document: Document) -> None: ...
