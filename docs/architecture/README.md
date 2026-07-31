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

