"""Role, ACL, and tenant-safe association persistence models."""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from enterprise_knowledge_persistence.models.base import Base

if TYPE_CHECKING:
    from enterprise_knowledge_persistence.models.identity import UserModel


class RoleModel(Base):
    __tablename__ = "roles"
    __table_args__ = (
        CheckConstraint("btrim(name) <> ''", name="role_name_nonempty"),
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "normalized_name"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("tenants.id"))
    name: Mapped[str] = mapped_column(String(200))
    normalized_name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class RolePermissionModel(Base):
    __tablename__ = "role_permissions"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "role_id"], ["roles.tenant_id", "roles.id"]),
        CheckConstraint(
            "permission IN ('read_documents', 'upload_documents', 'delete_documents', "
            "'read_contracts', 'read_customers', 'read_support_tickets', "
            "'view_sensitive_data', 'request_approval', 'approve_sensitive_action', "
            "'view_audit_logs', 'administer_tenant')",
            name="role_permission_valid",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    role_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    permission: Mapped[str] = mapped_column(String(64), primary_key=True)


class UserRoleModel(Base):
    __tablename__ = "user_roles"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "user_id"], ["users.tenant_id", "users.id"]),
        ForeignKeyConstraint(["tenant_id", "role_id"], ["roles.tenant_id", "roles.id"]),
    )

    tenant_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    role_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    user: Mapped["UserModel"] = relationship(back_populates="role_assignments")


class SourceRegistryModel(Base):
    __tablename__ = "source_registry"
    __table_args__ = (
        CheckConstraint(
            "source_type IN ('document', 'customer', 'contract', 'support_ticket')",
            name="source_registry_type_valid",
        ),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("tenants.id"), primary_key=True
    )
    source_type: Mapped[str] = mapped_column(String(32), primary_key=True)
    source_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)


class SourceACLModel(Base):
    __tablename__ = "source_acls"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "source_type", "source_id"],
            [
                "source_registry.tenant_id",
                "source_registry.source_type",
                "source_registry.source_id",
            ],
        ),
        CheckConstraint(
            "classification IN ('public', 'internal', 'confidential', 'restricted')",
            name="source_acl_classification_valid",
        ),
        UniqueConstraint("tenant_id", "id"),
        UniqueConstraint("tenant_id", "source_type", "source_id"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), index=True)
    source_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True))
    source_type: Mapped[str] = mapped_column(String(32))
    classification: Mapped[str] = mapped_column(String(32))
    public_within_tenant: Mapped[bool] = mapped_column(Boolean)


class SourceACLRoleModel(Base):
    __tablename__ = "source_acl_roles"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "acl_id"], ["source_acls.tenant_id", "source_acls.id"]),
        ForeignKeyConstraint(["tenant_id", "role_id"], ["roles.tenant_id", "roles.id"]),
    )

    tenant_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    acl_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    role_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)


class SourceACLUserModel(Base):
    __tablename__ = "source_acl_users"
    __table_args__ = (
        ForeignKeyConstraint(["tenant_id", "acl_id"], ["source_acls.tenant_id", "source_acls.id"]),
        ForeignKeyConstraint(["tenant_id", "user_id"], ["users.tenant_id", "users.id"]),
    )

    tenant_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    acl_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
