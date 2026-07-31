# PostgreSQL persistence architecture

The dependency direction is `persistence -> application -> domain`. The application package owns
aggregate-specific async repository and unit-of-work protocols. The persistence package owns
SQLAlchemy models, explicit mappings, psycopg configuration, database-error translation, and the
concrete transaction boundary.

## Aggregate storage

Tenant, User, Role, SourceACL, Document with DocumentVersion, Customer, Contract, and
SupportTicket are persisted. Conversations, runs, evidence, citations, approvals, and audit events
remain deferred. ORM instances never leave repositories.

Documents and versions use deferred composite foreign keys so the non-null active version belongs
to the same document and tenant. A persistence-only revision implements optimistic concurrency.
Versions are loaded in deterministic version order and collection loads use one batched version
query rather than one query per document.

SourceACL has a polymorphic source reference. A persistence-only source registry gives its
`(tenant_id, source_type, source_id)` tuple a concrete foreign-key target. Source repositories add
registry rows in the same transaction as their domain record.

## Tenant isolation

Every tenant-owned table and association carries `tenant_id`. Tenant-owned repository methods
require it and include it in the database predicate. Composite foreign keys prevent relationships
from crossing tenants even when UUIDs are known. Tests prove both hidden reads and rejected writes.

RLS is not part of this migration. Application database privileges must remain narrow, and any raw
SQL must follow the same tenant predicate rule. RLS requires a later ADR covering database roles,
`SET LOCAL` tenant context, privileged tenant administration, and connection-pool safety.

## Transactions and errors

One concrete unit of work opens one `AsyncSession` and shares it across all repositories. Commit
and rollback are explicit. Exceptional exits and clean exits without a completed transaction roll
back. SQLAlchemy and psycopg failures are translated to stable application-owned repository errors.
