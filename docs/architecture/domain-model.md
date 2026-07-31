# Core domain model

The domain package models tenant-owned business records and workflow state without persistence or
transport concerns. Every entity has a UUID identifier. References between aggregates are UUIDs
and every tenant-owned aggregate carries its tenant UUID explicitly.

## Identity and authorization

A `Tenant` owns users, roles, sources, business records, conversations, runs, approvals, and audit
events. A `User` has an external identity subject and tenant-local role IDs. A `Role` contains an
immutable set from the explicit `Permission` vocabulary; role names remain tenant-defined.

`SourceACL` targets one typed source. User and role references in an ACL include their tenant ID,
so construction rejects cross-tenant principals. `public_within_tenant` is an access rule and is
separate from source sensitivity classification. An empty, non-public ACL represents deny-all;
authorization evaluation is deferred.

## Knowledge and business records

`Document` is the aggregate root for one or more immutable `DocumentVersion` records. It owns one
active version ID, rejects foreign or duplicate versions, and becomes non-retrievable when
deleted. Customers own no subordinate state in this model. Contracts and support tickets refer to
customers by UUID; contracts also refer to their source document.

Repository-backed application services must later verify that cross-aggregate customer, document,
conversation, user, and run references exist and belong to the same tenant.

## Agent evidence and governance

A `Conversation` identifies a user thread. An `AgentRun` is one running attempt that can complete
or fail exactly once. `Evidence` records a typed source, locator, content representation, finite
score, retrieval time, and explicit authorization decision. A tenant-scoped `Citation` links one
claim UUID to one evidence UUID and distinguishes unverified, verified, and unsupported states.
Its `from_evidence` factory rejects evidence from another tenant. Construction from plain UUIDs
cannot prove referenced ownership; repository-backed application services must perform that
cross-aggregate check later.

An `ApprovalRequest` is created pending and resolves exactly once through `approve` or `reject`.
An `AuditEvent` is an immutable append-only record whose structured metadata is recursively copied
and frozen.

Open-ended business vocabularies such as approval types, run failure categories, and audit event
types use validated code values. Bounded lifecycle states and permissions use enums.
