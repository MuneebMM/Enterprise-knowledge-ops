"""Authorization repository ports."""

from typing import Protocol
from uuid import UUID

from enterprise_knowledge_domain import Role, SourceACL, SourceType


class RoleRepository(Protocol):
    async def add(self, role: Role) -> None: ...

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> Role | None: ...

    async def list(self, *, tenant_id: UUID, limit: int, offset: int = 0) -> tuple[Role, ...]: ...


class SourceACLRepository(Protocol):
    async def add(self, acl: SourceACL) -> None: ...

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> SourceACL | None: ...

    async def get_for_source(
        self, *, tenant_id: UUID, source_type: SourceType, source_id: UUID
    ) -> SourceACL | None: ...
