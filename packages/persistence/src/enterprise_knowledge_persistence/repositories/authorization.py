"""SQLAlchemy role and SourceACL repositories."""

from uuid import UUID

from enterprise_knowledge_domain import Role, SourceACL, SourceType
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from enterprise_knowledge_persistence.errors import database_operation
from enterprise_knowledge_persistence.mappers.authorization import (
    role_to_domain,
    role_to_model,
    source_acl_to_domain,
    source_acl_to_model,
)
from enterprise_knowledge_persistence.models import (
    RoleModel,
    RolePermissionModel,
    SourceACLModel,
    SourceACLRoleModel,
    SourceACLUserModel,
)
from enterprise_knowledge_persistence.repositories.common import flush, validate_page


class SqlAlchemyRoleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, role: Role) -> None:
        self._session.add(role_to_model(role))
        self._session.add_all(
            RolePermissionModel(
                tenant_id=role.tenant_id, role_id=role.id, permission=permission.value
            )
            for permission in sorted(role.permissions, key=lambda item: item.value)
        )
        await flush(self._session)

    async def _permissions(self, tenant_id: UUID, role_id: UUID) -> tuple[str, ...]:
        values = (
            await database_operation(
                lambda: self._session.scalars(
                    select(RolePermissionModel.permission)
                    .where(
                        RolePermissionModel.tenant_id == tenant_id,
                        RolePermissionModel.role_id == role_id,
                    )
                    .order_by(RolePermissionModel.permission)
                )
            )
        ).all()
        return tuple(values)

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> Role | None:
        model = await database_operation(
            lambda: self._session.scalar(
                select(RoleModel).where(RoleModel.tenant_id == tenant_id, RoleModel.id == entity_id)
            )
        )
        if model is None:
            return None
        return role_to_domain(model, await self._permissions(tenant_id, entity_id))

    async def list(self, *, tenant_id: UUID, limit: int, offset: int = 0) -> tuple[Role, ...]:
        validate_page(limit, offset)
        models = (
            await database_operation(
                lambda: self._session.scalars(
                    select(RoleModel)
                    .where(RoleModel.tenant_id == tenant_id)
                    .order_by(RoleModel.created_at, RoleModel.id)
                    .limit(limit)
                    .offset(offset)
                )
            )
        ).all()
        if not models:
            return ()
        role_ids = [model.id for model in models]
        rows = (
            await database_operation(
                lambda: self._session.execute(
                    select(RolePermissionModel.role_id, RolePermissionModel.permission)
                    .where(
                        RolePermissionModel.tenant_id == tenant_id,
                        RolePermissionModel.role_id.in_(role_ids),
                    )
                    .order_by(RolePermissionModel.role_id, RolePermissionModel.permission)
                )
            )
        ).all()
        permissions: dict[UUID, list[str]] = {role_id: [] for role_id in role_ids}
        for role_id, permission in rows:
            permissions[role_id].append(permission)
        return tuple(role_to_domain(model, permissions[model.id]) for model in models)


class SqlAlchemySourceACLRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, acl: SourceACL) -> None:
        self._session.add(source_acl_to_model(acl))
        self._session.add_all(
            SourceACLRoleModel(tenant_id=acl.tenant_id, acl_id=acl.id, role_id=reference.role_id)
            for reference in sorted(acl.allowed_roles, key=lambda item: str(item.role_id))
        )
        self._session.add_all(
            SourceACLUserModel(tenant_id=acl.tenant_id, acl_id=acl.id, user_id=reference.user_id)
            for reference in sorted(acl.allowed_users, key=lambda item: str(item.user_id))
        )
        await flush(self._session)

    async def _to_domain(self, model: SourceACLModel) -> SourceACL:
        role_ids = (
            await database_operation(
                lambda: self._session.scalars(
                    select(SourceACLRoleModel.role_id).where(
                        SourceACLRoleModel.tenant_id == model.tenant_id,
                        SourceACLRoleModel.acl_id == model.id,
                    )
                )
            )
        ).all()
        user_ids = (
            await database_operation(
                lambda: self._session.scalars(
                    select(SourceACLUserModel.user_id).where(
                        SourceACLUserModel.tenant_id == model.tenant_id,
                        SourceACLUserModel.acl_id == model.id,
                    )
                )
            )
        ).all()
        return source_acl_to_domain(model, role_ids, user_ids)

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> SourceACL | None:
        model = await database_operation(
            lambda: self._session.scalar(
                select(SourceACLModel).where(
                    SourceACLModel.tenant_id == tenant_id, SourceACLModel.id == entity_id
                )
            )
        )
        return await self._to_domain(model) if model is not None else None

    async def get_for_source(
        self, *, tenant_id: UUID, source_type: SourceType, source_id: UUID
    ) -> SourceACL | None:
        model = await database_operation(
            lambda: self._session.scalar(
                select(SourceACLModel).where(
                    SourceACLModel.tenant_id == tenant_id,
                    SourceACLModel.source_type == source_type.value,
                    SourceACLModel.source_id == source_id,
                )
            )
        )
        return await self._to_domain(model) if model is not None else None
