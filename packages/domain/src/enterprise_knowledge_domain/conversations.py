"""User conversations and individual agent execution attempts."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from enterprise_knowledge_domain.common import (
    DomainCode,
    require_text,
    require_type,
    require_utc,
    require_uuid,
)
from enterprise_knowledge_domain.exceptions import InvalidStateTransition, InvariantViolation


class ConversationStatus(StrEnum):
    ACTIVE = "active"
    CLOSED = "closed"


class AgentRunStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentRunFailureCategory(DomainCode):
    """Extensible category explaining why an agent run failed."""


@dataclass(frozen=True, slots=True)
class Conversation:
    id: UUID
    tenant_id: UUID
    user_id: UUID
    status: ConversationStatus
    created_at: datetime

    def __post_init__(self) -> None:
        require_uuid(self.id, "id")
        require_uuid(self.tenant_id, "tenant_id")
        require_uuid(self.user_id, "user_id")
        require_type(self.status, ConversationStatus, "status")
        object.__setattr__(self, "created_at", require_utc(self.created_at, "created_at"))


class AgentRun:
    """One execution attempt with controlled terminal transitions."""

    __slots__ = (
        "_completed_at",
        "_conversation_id",
        "_failure_category",
        "_id",
        "_initiating_user_id",
        "_request_correlation_id",
        "_started_at",
        "_status",
        "_tenant_id",
    )

    def __init__(
        self,
        *,
        id: UUID,
        tenant_id: UUID,
        conversation_id: UUID,
        initiating_user_id: UUID,
        started_at: datetime,
        request_correlation_id: str,
    ) -> None:
        self._id = require_uuid(id, "id")
        self._tenant_id = require_uuid(tenant_id, "tenant_id")
        self._conversation_id = require_uuid(conversation_id, "conversation_id")
        self._initiating_user_id = require_uuid(initiating_user_id, "initiating_user_id")
        self._started_at = require_utc(started_at, "started_at")
        self._request_correlation_id = require_text(
            request_correlation_id, "request_correlation_id"
        )
        self._status = AgentRunStatus.RUNNING
        self._completed_at: datetime | None = None
        self._failure_category: AgentRunFailureCategory | None = None

    @property
    def id(self) -> UUID:
        return self._id

    @property
    def tenant_id(self) -> UUID:
        return self._tenant_id

    @property
    def conversation_id(self) -> UUID:
        return self._conversation_id

    @property
    def initiating_user_id(self) -> UUID:
        return self._initiating_user_id

    @property
    def started_at(self) -> datetime:
        return self._started_at

    @property
    def request_correlation_id(self) -> str:
        return self._request_correlation_id

    @property
    def status(self) -> AgentRunStatus:
        return self._status

    @property
    def completed_at(self) -> datetime | None:
        return self._completed_at

    @property
    def failure_category(self) -> AgentRunFailureCategory | None:
        return self._failure_category

    def complete(self, completed_at: datetime) -> None:
        completed_at = self._validate_completion(completed_at)
        self._completed_at = completed_at
        self._status = AgentRunStatus.COMPLETED

    def fail(self, completed_at: datetime, category: AgentRunFailureCategory) -> None:
        completed_at = self._validate_completion(completed_at)
        if not isinstance(category, AgentRunFailureCategory):
            raise InvariantViolation("category must be an AgentRunFailureCategory")
        self._completed_at = completed_at
        self._failure_category = category
        self._status = AgentRunStatus.FAILED

    def _validate_completion(self, completed_at: datetime) -> datetime:
        if self._status is not AgentRunStatus.RUNNING:
            raise InvalidStateTransition("terminal agent runs cannot transition again")
        completed_at = require_utc(completed_at, "completed_at")
        if completed_at < self._started_at:
            raise InvariantViolation("completed_at cannot precede started_at")
        return completed_at
