"""Identity repository ports."""

from collections.abc import Collection
from typing import Protocol
from uuid import UUID

from enterprise_knowledge_domain import Tenant, User


class TenantRepository(Protocol):
    async def add(self, tenant: Tenant) -> None: ...

    async def get_by_id(self, entity_id: UUID) -> Tenant | None: ...

    async def get_by_name(self, name: str) -> Tenant | None: ...

    async def list(self, *, limit: int, offset: int = 0) -> tuple[Tenant, ...]: ...


class UserRepository(Protocol):
    async def add(self, user: User) -> None: ...

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> User | None: ...

    async def get_by_external_subject(
        self, *, tenant_id: UUID, external_subject: str
    ) -> User | None: ...

    async def replace_role_assignments(
        self, *, tenant_id: UUID, user_id: UUID, role_ids: Collection[UUID]
    ) -> User: ...
