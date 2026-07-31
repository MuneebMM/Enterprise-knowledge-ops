"""Agent-run and human-approval lifecycle invariants."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from enterprise_knowledge_domain import (
    AgentRun,
    AgentRunFailureCategory,
    AgentRunStatus,
    ApprovalRequest,
    ApprovalStatus,
    ApprovalType,
    Conversation,
    ConversationStatus,
    InvalidStateTransition,
    InvariantViolation,
)

NOW = datetime(2026, 8, 1, tzinfo=UTC)


def agent_run() -> AgentRun:
    return AgentRun(
        id=uuid4(),
        tenant_id=uuid4(),
        conversation_id=uuid4(),
        initiating_user_id=uuid4(),
        started_at=NOW,
        request_correlation_id="request-123",
    )


def approval() -> ApprovalRequest:
    return ApprovalRequest(
        id=uuid4(),
        tenant_id=uuid4(),
        agent_run_id=uuid4(),
        requester_id=uuid4(),
        approval_type=ApprovalType("export_sensitive_data"),
        reason="Customer request",
        requested_at=NOW,
    )


def test_conversation_has_explicit_tenant_user_and_lifecycle() -> None:
    conversation = Conversation(
        id=uuid4(),
        tenant_id=uuid4(),
        user_id=uuid4(),
        status=ConversationStatus.ACTIVE,
        created_at=NOW,
    )
    assert conversation.status is ConversationStatus.ACTIVE


def test_agent_run_completion_records_terminal_timestamp() -> None:
    run = agent_run()
    completed_at = NOW + timedelta(seconds=2)
    run.complete(completed_at)
    assert run.status is AgentRunStatus.COMPLETED
    assert run.completed_at == completed_at
    assert run.failure_category is None


def test_failed_run_requires_explicit_extensible_category() -> None:
    run = agent_run()
    category = AgentRunFailureCategory("provider_timeout")
    run.fail(NOW + timedelta(seconds=2), category)
    assert run.status is AgentRunStatus.FAILED
    assert run.failure_category == category


def test_agent_run_rejects_invalid_time_and_repeated_transition() -> None:
    run = agent_run()
    with pytest.raises(InvariantViolation, match="cannot precede"):
        run.complete(NOW - timedelta(seconds=1))
    run.fail(NOW, AgentRunFailureCategory("internal"))
    with pytest.raises(InvalidStateTransition):
        run.complete(NOW + timedelta(seconds=1))


def test_pending_approval_has_no_resolution_data() -> None:
    request = approval()
    assert request.status is ApprovalStatus.PENDING
    assert request.resolver_id is None
    assert request.resolved_at is None
    assert request.resolution_comment is None


@pytest.mark.parametrize("resolution", ["approve", "reject"])
def test_approval_terminal_transitions_require_resolver_and_time(resolution: str) -> None:
    request = approval()
    resolver_id = uuid4()
    method = request.approve if resolution == "approve" else request.reject
    method(resolver_id=resolver_id, resolved_at=NOW + timedelta(seconds=1), comment=" reviewed ")
    expected = ApprovalStatus.APPROVED if resolution == "approve" else ApprovalStatus.REJECTED
    assert request.status is expected
    assert request.resolver_id == resolver_id
    assert request.resolution_comment == "reviewed"
    with pytest.raises(InvalidStateTransition):
        request.reject(resolver_id=resolver_id, resolved_at=NOW + timedelta(seconds=2))


def test_approval_rejects_resolution_before_request() -> None:
    with pytest.raises(InvariantViolation, match="cannot precede"):
        approval().approve(resolver_id=uuid4(), resolved_at=NOW - timedelta(seconds=1))
