# TASK-002B: PostgreSQL persistence foundation

## Goal

Persist the first enterprise aggregates through application-owned repository protocols and an
explicit async unit of work, while keeping the domain independent of persistence frameworks.

## Decisions

- Add installable application and persistence workspace packages.
- Use SQLAlchemy 2 async APIs with psycopg 3 and reviewed Alembic migrations.
- Store portable strings with database checks instead of PostgreSQL enums.
- Require tenant predicates and composite tenant-aware foreign keys.
- Use a persistence-only source registry for polymorphic ACL ownership.
- Use a persistence-only optimistic revision for mutable Documents.
- Roll back clean unit-of-work exits that did not explicitly commit or roll back.
- Defer RLS, FastAPI session wiring, and all deferred domain aggregates.

## Limitations

RLS is deferred, so a future raw SQL adapter could bypass repository scoping. Document state must
be loaded and saved in the same unit of work; detached state is rejected. Deleted Documents cannot
be inserted as new aggregates because the domain intentionally hides their content versions.
String check vocabularies require migrations when bounded domain enums evolve.

## Verification

The implementation is complete only after frozen synchronization, Ruff formatting/linting, strict
mypy, unit tests, real PostgreSQL integration tests, empty upgrade/downgrade/re-upgrade, frontend
checks, Compose validation, forbidden-import inspection, and Git whitespace/status inspection are
run and reported.
