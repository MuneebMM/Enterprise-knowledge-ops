"""Shared domain values and narrowly reusable validation helpers."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from math import isfinite
from types import MappingProxyType
from uuid import UUID

from enterprise_knowledge_domain.exceptions import InvariantViolation

type MetadataScalar = str | int | float | bool | None
type MetadataValue = MetadataScalar | tuple[MetadataValue, ...] | Mapping[str, MetadataValue]


def require_uuid(value: UUID, field_name: str) -> UUID:
    """Require a UUID rather than accepting an implicitly coercible identifier."""
    if not isinstance(value, UUID):
        raise InvariantViolation(f"{field_name} must be a UUID")
    return value


def require_type[T](value: object, expected_type: type[T], field_name: str) -> T:
    """Require an explicit domain value rather than accepting a raw lookalike."""
    if not isinstance(value, expected_type):
        raise InvariantViolation(f"{field_name} must be a {expected_type.__name__}")
    return value


def require_text(value: str, field_name: str) -> str:
    """Trim a required textual value and reject empty content."""
    if not isinstance(value, str):
        raise InvariantViolation(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise InvariantViolation(f"{field_name} cannot be empty")
    return normalized


def require_utc(value: datetime, field_name: str) -> datetime:
    """Require an aware UTC instant and return it normalized to UTC."""
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise InvariantViolation(f"{field_name} must be timezone-aware")
    if value.utcoffset() != UTC.utcoffset(value):
        raise InvariantViolation(f"{field_name} must be in UTC")
    return value.astimezone(UTC)


def unique_frozenset[T](values: Iterable[T], field_name: str) -> frozenset[T]:
    """Copy an iterable while detecting duplicates instead of silently discarding them."""
    copied = tuple(values)
    unique = frozenset(copied)
    if len(copied) != len(unique):
        raise InvariantViolation(f"{field_name} cannot contain duplicates")
    return unique


def _freeze_metadata_value(value: object, field_name: str) -> MetadataValue:
    if value is None or isinstance(value, str | int | bool):
        return value
    if isinstance(value, float):
        if not isfinite(value):
            raise InvariantViolation(f"{field_name} cannot contain non-finite numbers")
        return value
    if isinstance(value, Mapping):
        frozen: dict[str, MetadataValue] = {}
        for key, nested in value.items():
            if not isinstance(key, str) or not key:
                raise InvariantViolation(f"{field_name} keys must be non-empty strings")
            frozen[key] = _freeze_metadata_value(nested, field_name)
        return MappingProxyType(frozen)
    if isinstance(value, list | tuple):
        return tuple(_freeze_metadata_value(item, field_name) for item in value)
    raise InvariantViolation(f"{field_name} contains an unsupported value")


def freeze_metadata(value: Mapping[str, object], field_name: str) -> Mapping[str, MetadataValue]:
    """Defensively copy and recursively freeze structured metadata."""
    frozen = _freeze_metadata_value(value, field_name)
    if not isinstance(frozen, Mapping):
        raise InvariantViolation(f"{field_name} must be a mapping")
    return frozen


class SourceType(StrEnum):
    """Initial kinds of tenant-owned enterprise information sources."""

    DOCUMENT = "document"
    CUSTOMER = "customer"
    CONTRACT = "contract"
    SUPPORT_TICKET = "support_ticket"


class SourceClassification(StrEnum):
    """Explicit sensitivity classification independent of ACL visibility."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass(frozen=True, slots=True)
class DomainCode:
    """Validated extensible vocabulary value."""

    value: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", require_text(self.value, "code"))


@dataclass(frozen=True, slots=True)
class SourceLocator:
    """Opaque source-specific locator retained without interpreting it."""

    value: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "value", require_text(self.value, "source locator"))


@dataclass(frozen=True, slots=True)
class RoleReference:
    """A role identifier scoped to its owning tenant."""

    tenant_id: UUID
    role_id: UUID

    def __post_init__(self) -> None:
        require_uuid(self.tenant_id, "tenant_id")
        require_uuid(self.role_id, "role_id")


@dataclass(frozen=True, slots=True)
class UserReference:
    """A user identifier scoped to its owning tenant."""

    tenant_id: UUID
    user_id: UUID

    def __post_init__(self) -> None:
        require_uuid(self.tenant_id, "tenant_id")
        require_uuid(self.user_id, "user_id")
