# Architecture

The system begins as a modular monolith. FastAPI owns HTTP transport and composition; business
rules belong in framework-independent packages. Dependencies point inward from delivery and
provider adapters toward domain contracts. Provider SDKs must remain behind interfaces owned by
the consuming capability.

```text
apps/api ─────┐
workers ──────┼──> application capabilities ──> domain
providers ────┘              │
                             └──> provider interfaces
```

Database-facing interfaces are asynchronous. Request data, tenant context, and settings are
explicit inputs rather than mutable globals. PostgreSQL/pgvector, Redis, OpenSearch, and MinIO
are available locally but are not application dependencies until an owned use case integrates
them. See [ADR 0001](../adr/0001-modular-monolith.md).

The first PostgreSQL adapter and its tenant/transaction boundaries are described in
[persistence.md](persistence.md) and [ADR 0003](../adr/0003-separate-domain-and-persistence-models.md).

The core business vocabulary is an installable pure-Python package. See the
[domain model](domain-model.md) and [ADR 0002](../adr/0002-framework-independent-domain.md).
