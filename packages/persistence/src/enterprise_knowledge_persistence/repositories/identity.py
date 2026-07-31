"""SQLAlchemy identity repositories."""

from collections.abc import Collection
from uuid import UUID

from enterprise_knowledge_application.exceptions import EntityNotFoundError
from enterprise_knowledge_domain import Tenant, User
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from enterprise_knowledge_persistence.errors import database_operation
from enterprise_knowledge_persistence.mappers.identity import (
    normalize_name,
    tenant_to_domain,
    tenant_to_model,
    user_to_domain,
    user_to_model,
)
from enterprise_knowledge_persistence.models import TenantModel, UserModel, UserRoleModel
from enterprise_knowledge_persistence.repositories.common import flush, validate_page


class SqlAlchemyTenantRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, tenant: Tenant) -> None:
        self._session.add(tenant_to_model(tenant))
        await flush(self._session)

    async def get_by_id(self, entity_id: UUID) -> Tenant | None:
        model = await database_operation(
            lambda: self._session.scalar(select(TenantModel).where(TenantModel.id == entity_id))
        )
        return tenant_to_domain(model) if model is not None else None

    async def get_by_name(self, name: str) -> Tenant | None:
        model = await database_operation(
            lambda: self._session.scalar(
                select(TenantModel).where(
                    TenantModel.normalized_name == normalize_name(name.strip())
                )
            )
        )
        return tenant_to_domain(model) if model is not None else None

    async def list(self, *, limit: int, offset: int = 0) -> tuple[Tenant, ...]:
        validate_page(limit, offset)
        models = (
            await database_operation(
                lambda: self._session.scalars(
                    select(TenantModel)
                    .order_by(TenantModel.created_at, TenantModel.id)
                    .limit(limit)
                    .offset(offset)
                )
            )
        ).all()
        return tuple(tenant_to_domain(model) for model in models)


class SqlAlchemyUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, user: User) -> None:
        model = user_to_model(user)
        model.role_assignments = [
            UserRoleModel(tenant_id=user.tenant_id, user_id=user.id, role_id=role_id)
            for role_id in sorted(user.role_ids, key=str)
        ]
        self._session.add(model)
        await flush(self._session)

    async def _to_domain(self, model: UserModel) -> User:
        roles = (
            await database_operation(
                lambda: self._session.scalars(
                    select(UserRoleModel.role_id)
                    .where(
                        UserRoleModel.tenant_id == model.tenant_id,
                        UserRoleModel.user_id == model.id,
                    )
                    .order_by(UserRoleModel.role_id)
                )
            )
        ).all()
        return user_to_domain(model, roles)

    async def get_by_id(self, *, tenant_id: UUID, entity_id: UUID) -> User | None:
        model = await database_operation(
            lambda: self._session.scalar(
                select(UserModel).where(UserModel.tenant_id == tenant_id, UserModel.id == entity_id)
            )
        )
        return await self._to_domain(model) if model is not None else None

    async def get_by_external_subject(
        self, *, tenant_id: UUID, external_subject: str
    ) -> User | None:
        model = await database_operation(
            lambda: self._session.scalar(
                select(UserModel).where(
                    UserModel.tenant_id == tenant_id,
                    UserModel.external_subject == external_subject.strip(),
                )
            )
        )
        return await self._to_domain(model) if model is not None else None

    async def replace_role_assignments(
        self, *, tenant_id: UUID, user_id: UUID, role_ids: Collection[UUID]
    ) -> User:
        model = await database_operation(
            lambda: self._session.scalar(
                select(UserModel).where(UserModel.tenant_id == tenant_id, UserModel.id == user_id)
            )
        )
        if model is None:
            raise EntityNotFoundError("User not found")
        await database_operation(
            lambda: self._session.execute(
                delete(UserRoleModel).where(
                    UserRoleModel.tenant_id == tenant_id, UserRoleModel.user_id == user_id
                )
            )
        )
        self._session.add_all(
            UserRoleModel(tenant_id=tenant_id, user_id=user_id, role_id=role_id)
            for role_id in sorted(set(role_ids), key=str)
        )
        await flush(self._session)
        return user_to_domain(model, role_ids)
