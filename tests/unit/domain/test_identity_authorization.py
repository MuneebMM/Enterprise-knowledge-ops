"""Identity and authorization domain invariants."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from enterprise_knowledge_domain import (
    InvariantViolation,
    Permission,
    Role,
    RoleReference,
    SourceACL,
    SourceClassification,
    SourceType,
    Tenant,
    TenantStatus,
    User,
    UserReference,
    UserStatus,
)

NOW = datetime(2026, 8, 1, tzinfo=UTC)


def test_tenant_and_user_normalize_values_and_copy_roles() -> None:
    tenant_id = uuid4()
    tenant = Tenant(id=tenant_id, name="  Acme  ", status=TenantStatus.ACTIVE, created_at=NOW)
    role_ids = [uuid4()]
    user = User(
        id=uuid4(),
        tenant_id=tenant_id,
        external_subject=" oidc|123 ",
        email=" Person@EXAMPLE.COM ",
        display_name=" Example Person ",
        role_ids=role_ids,
        status=UserStatus.DISABLED,
        created_at=NOW,
    )
    role_ids.append(uuid4())

    assert tenant.name == "Acme"
    assert user.email == "person@example.com"
    assert user.external_subject == "oidc|123"
    assert len(user.role_ids) == 1
    assert user.status is UserStatus.DISABLED


@pytest.mark.parametrize("value", ["", "   "])
def test_required_identity_text_rejects_empty_values(value: str) -> None:
    with pytest.raises(InvariantViolation):
        Tenant(id=uuid4(), name=value, status=TenantStatus.ACTIVE, created_at=NOW)

    with pytest.raises(InvariantViolation):
        User(
            id=uuid4(),
            tenant_id=uuid4(),
            external_subject=value,
            email="person@example.com",
            display_name="Person",
            role_ids=(),
            status=UserStatus.ACTIVE,
            created_at=NOW,
        )


@pytest.mark.parametrize("email", ["missing-at", "@example.com", "person@", "a@b@example.com"])
def test_user_rejects_malformed_basic_email(email: str) -> None:
    with pytest.raises(InvariantViolation):
        User(
            id=uuid4(),
            tenant_id=uuid4(),
            external_subject="subject",
            email=email,
            display_name="Person",
            role_ids=(),
            status=UserStatus.ACTIVE,
            created_at=NOW,
        )


def test_user_and_role_reject_duplicate_assignments() -> None:
    duplicate_role_id = uuid4()
    with pytest.raises(InvariantViolation, match="duplicates"):
        User(
            id=uuid4(),
            tenant_id=uuid4(),
            external_subject="subject",
            email="person@example.com",
            display_name="Person",
            role_ids=[duplicate_role_id, duplicate_role_id],
            status=UserStatus.ACTIVE,
            created_at=NOW,
        )

    with pytest.raises(InvariantViolation, match="duplicates"):
        Role(
            id=uuid4(),
            tenant_id=uuid4(),
            name="Auditor",
            permissions=[Permission.VIEW_AUDIT_LOGS, Permission.VIEW_AUDIT_LOGS],
            created_at=NOW,
        )


def test_role_supports_explicit_permission_vocabulary() -> None:
    role = Role(
        id=uuid4(),
        tenant_id=uuid4(),
        name="Knowledge steward",
        permissions=list(Permission),
        created_at=NOW,
    )
    assert len(role.permissions) == 11
    assert Permission.ADMINISTER_TENANT in role.permissions


def test_acl_rejects_duplicates_and_cross_tenant_principals() -> None:
    tenant_id = uuid4()
    role = RoleReference(tenant_id=tenant_id, role_id=uuid4())
    with pytest.raises(InvariantViolation, match="duplicates"):
        SourceACL(
            id=uuid4(),
            tenant_id=tenant_id,
            source_id=uuid4(),
            source_type=SourceType.DOCUMENT,
            classification=SourceClassification.CONFIDENTIAL,
            public_within_tenant=False,
            allowed_roles=[role, role],
        )

    with pytest.raises(InvariantViolation, match="ACL tenant"):
        SourceACL(
            id=uuid4(),
            tenant_id=tenant_id,
            source_id=uuid4(),
            source_type=SourceType.DOCUMENT,
            classification=SourceClassification.RESTRICTED,
            public_within_tenant=False,
            allowed_users=[UserReference(tenant_id=uuid4(), user_id=uuid4())],
        )


def test_acl_rejects_principals_in_the_wrong_collection() -> None:
    tenant_id = uuid4()
    wrong_reference = UserReference(tenant_id=tenant_id, user_id=uuid4())
    with pytest.raises(InvariantViolation, match="RoleReference"):
        SourceACL(
            id=uuid4(),
            tenant_id=tenant_id,
            source_id=uuid4(),
            source_type=SourceType.DOCUMENT,
            classification=SourceClassification.INTERNAL,
            public_within_tenant=False,
            # Deliberately violate the annotation to exercise the construction boundary.
            allowed_roles=[wrong_reference],  # type: ignore[list-item]
        )


def test_acl_rejects_role_reference_in_allowed_users() -> None:
    tenant_id = uuid4()
    wrong_reference = RoleReference(tenant_id=tenant_id, role_id=uuid4())
    with pytest.raises(InvariantViolation, match="UserReference"):
        SourceACL(
            id=uuid4(),
            tenant_id=tenant_id,
            source_id=uuid4(),
            source_type=SourceType.DOCUMENT,
            classification=SourceClassification.INTERNAL,
            public_within_tenant=False,
            # Deliberately violate the annotation to exercise the construction boundary.
            allowed_users=[wrong_reference],  # type: ignore[list-item]
        )


def test_acl_explicitly_represents_public_and_deny_all_access() -> None:
    public_acl = SourceACL(
        id=uuid4(),
        tenant_id=uuid4(),
        source_id=uuid4(),
        source_type=SourceType.CUSTOMER,
        classification=SourceClassification.INTERNAL,
        public_within_tenant=True,
    )
    deny_all_acl = SourceACL(
        id=uuid4(),
        tenant_id=uuid4(),
        source_id=uuid4(),
        source_type=SourceType.CONTRACT,
        classification=SourceClassification.RESTRICTED,
        public_within_tenant=False,
    )
    assert public_acl.public_within_tenant is True
    assert not deny_all_acl.allowed_roles and not deny_all_acl.allowed_users
