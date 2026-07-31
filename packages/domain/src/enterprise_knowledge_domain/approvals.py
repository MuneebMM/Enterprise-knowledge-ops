"""Human approval requests with controlled terminal resolution."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from enterprise_knowledge_domain.common import DomainCode, require_text, require_utc, require_uuid
from enterprise_knowledge_domain.exceptions import InvalidStateTransition, InvariantViolation


class ApprovalType(DomainCode):
    """Extensible kind of sensitive action requiring approval."""


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ApprovalRequest:
    """A pending request resolved only through approve or reject."""

    __slots__ = (
        "_agent_run_id",
        "_approval_type",
        "_id",
        "_reason",
        "_requested_at",
        "_requester_id",
        "_resolution_comment",
        "_resolved_at",
        "_resolver_id",
        "_status",
        "_tenant_id",
    )

    def __init__(
        self,
        *,
        id: UUID,
        tenant_id: UUID,
        agent_run_id: UUID,
        requester_id: UUID,
        approval_type: ApprovalType,
        reason: str,
        requested_at: datetime,
    ) -> None:
        self._id = require_uuid(id, "id")
        self._tenant_id = require_uuid(tenant_id, "tenant_id")
        self._agent_run_id = require_uuid(agent_run_id, "agent_run_id")
        self._requester_id = require_uuid(requester_id, "requester_id")
        if not isinstance(approval_type, ApprovalType):
            raise InvariantViolation("approval_type must be an ApprovalType")
        self._approval_type = approval_type
        self._reason = require_text(reason, "reason")
        self._requested_at = require_utc(requested_at, "requested_at")
        self._status = ApprovalStatus.PENDING
        self._resolved_at: datetime | None = None
        self._resolver_id: UUID | None = None
        self._resolution_comment: str | None = None

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def tenant_id(self) -> UUID:
        return self._tenant_id

    @property
    def agent_run_id(self) -> UUID:
        return self._agent_run_id

    @property
    def requester_id(self) -> UUID:
        return self._requester_id

    @property
    def approval_type(self) -> ApprovalType:
        return self._approval_type

    @property
    def reason(self) -> str:
        return self._reason

    @property
    def requested_at(self) -> datetime:
        return self._requested_at

    @property
    def status(self) -> ApprovalStatus:
        return self._status

    @property
    def resolved_at(self) -> datetime | None:
        return self._resolved_at

    @property
    def resolver_id(self) -> UUID | None:
        return self._resolver_id

    @property
    def resolution_comment(self) -> str | None:
        return self._resolution_comment

    def approve(
        self, *, resolver_id: UUID, resolved_at: datetime, comment: str | None = None
    ) -> None:
        self._resolve(
            status=ApprovalStatus.APPROVED,
            resolver_id=resolver_id,
            resolved_at=resolved_at,
            comment=comment,
        )

    def reject(
        self, *, resolver_id: UUID, resolved_at: datetime, comment: str | None = None
    ) -> None:
        self._resolve(
            status=ApprovalStatus.REJECTED,
            resolver_id=resolver_id,
            resolved_at=resolved_at,
            comment=comment,
        )

    def _resolve(
        self,
        *,
        status: ApprovalStatus,
        resolver_id: UUID,
        resolved_at: datetime,
        comment: str | None,
    ) -> None:
        if self._status is not ApprovalStatus.PENDING:
            raise InvalidStateTransition("terminal approval requests cannot be resolved again")
        resolver_id = require_uuid(resolver_id, "resolver_id")
        resolved_at = require_utc(resolved_at, "resolved_at")
        if resolved_at < self._requested_at:
            raise InvariantViolation("resolved_at cannot precede requested_at")
        normalized_comment = (
            require_text(comment, "resolution_comment") if comment is not None else None
        )
        self._resolver_id = resolver_id
        self._resolved_at = resolved_at
        self._resolution_comment = normalized_comment
        self._status = status
