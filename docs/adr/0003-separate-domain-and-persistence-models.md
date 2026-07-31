# ADR 0003: Separate domain and persistence models

- Status: Accepted
- Date: 2026-07-31

## Context

The core model must remain reusable by HTTP delivery, workers, and tests without acquiring ORM,
driver, or migration behavior. PostgreSQL also needs constraints, normalized lookup fields, join
tables, and concurrency metadata that are not business concepts.

## Decision

Repository and unit-of-work protocols belong to the framework-independent application package.
The persistence package implements those ports with SQLAlchemy 2 async models and explicit
aggregate-specific mappers. ORM models, sessions, revisions, and database exceptions never cross
the adapter boundary. Schema changes are applied only through reviewed Alembic migrations.

Tenant-owned relationships use composite tenant-aware foreign keys. Repository reads also require
tenant context. PostgreSQL row-level security is deferred until production roles and transaction
tenant context are designed; raw SQL therefore remains a documented residual isolation risk.

Documents use a persistence-only revision checked by aggregate-specific `save` operations. A
document must be loaded and saved through the same unit of work, preventing stale state from
silently overwriting a newer revision without adding persistence metadata to the domain.

## Consequences

Mapping code is explicit and intentionally repetitive. Database schema evolution can proceed
without changing domain constructors, and domain tests remain independent of PostgreSQL. Adapter
tests require real PostgreSQL rather than SQLite. Future RLS work must preserve the existing
tenant-scoped repository contract.
