"""Tenant and user persistence models."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from enterprise_knowledge_persistence.models.base import Base

if TYPE_CHECKING:
    from enterprise_knowledge_persistence.models.authorization import UserRoleModel


class TenantModel(Base):
    __tablename__ = "tenants"
    __table_args__ = (
        CheckConstraint("btrim(name) <> ''", name="tenant_name_nonempty"),
        CheckConstraint(
            "status IN ('active', 'suspended', 'deactivated')", name="tenant_status_valid"
        ),
        UniqueConstraint("normalized_name"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    normalized_name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class UserModel(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("btrim(external_subject) <> ''", name="user_subject_nonempty"),
        CheckConstraint("btrim(email) <> ''", name="user_email_nonempty"),
        CheckConstraint("btrim(display_name) <> ''", name="user_display_name_nonempty"),
        CheckConstraint("status IN ('active', 'disabled')", name="user_status_valid"),
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "external_subject"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="RESTRICT"), index=True
    )
    external_subject: Mapped[str] = mapped_column(String(512))
    email: Mapped[str] = mapped_column(String(320))
    display_name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    role_assignments: Mapped[list["UserRoleModel"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
