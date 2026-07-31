"""Framework-independent Enterprise Knowledge Operations domain model."""

from enterprise_knowledge_domain.approvals import ApprovalRequest, ApprovalStatus, ApprovalType
from enterprise_knowledge_domain.audit import AuditEvent, AuditEventType
from enterprise_knowledge_domain.authorization import Permission, Role, SourceACL
from enterprise_knowledge_domain.common import (
    RoleReference,
    SourceClassification,
    SourceLocator,
    SourceType,
    UserReference,
)
from enterprise_knowledge_domain.contracts import Contract, ContractStatus
from enterprise_knowledge_domain.conversations import (
    AgentRun,
    AgentRunFailureCategory,
    AgentRunStatus,
    Conversation,
    ConversationStatus,
)
from enterprise_knowledge_domain.customers import Customer, CustomerStatus
from enterprise_knowledge_domain.documents import Document, DocumentStatus, DocumentVersion
from enterprise_knowledge_domain.evidence import (
    Citation,
    CitationStatus,
    Evidence,
    EvidenceAuthorizationDecision,
)
from enterprise_knowledge_domain.exceptions import (
    DomainError,
    InvalidStateTransition,
    InvariantViolation,
)
from enterprise_knowledge_domain.identity import Tenant, TenantStatus, User, UserStatus
from enterprise_knowledge_domain.tickets import SupportTicket, TicketPriority, TicketStatus

__all__ = [
    "AgentRun",
    "AgentRunFailureCategory",
    "AgentRunStatus",
    "ApprovalRequest",
    "ApprovalStatus",
    "ApprovalType",
    "AuditEvent",
    "AuditEventType",
    "Citation",
    "CitationStatus",
    "Contract",
    "ContractStatus",
    "Conversation",
    "ConversationStatus",
    "Customer",
    "CustomerStatus",
    "Document",
    "DocumentStatus",
    "DocumentVersion",
    "DomainError",
    "Evidence",
    "EvidenceAuthorizationDecision",
    "InvalidStateTransition",
    "InvariantViolation",
    "Permission",
    "Role",
    "RoleReference",
    "SourceACL",
    "SourceClassification",
    "SourceLocator",
    "SourceType",
    "SupportTicket",
    "Tenant",
    "TenantStatus",
    "TicketPriority",
    "TicketStatus",
    "User",
    "UserReference",
    "UserStatus",
]
