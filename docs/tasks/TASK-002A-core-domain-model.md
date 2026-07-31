# TASK-002A: Core domain model

## Goal

Create the initial pure-Python, multi-tenant domain model for Enterprise Knowledge Operations with
explicit construction invariants, immutable records, and controlled lifecycle transitions.

## Exclusions

This task does not add persistence, repositories, migrations, API schemas or routes,
authentication, authorization evaluation, retrieval, embeddings, graph or search integrations,
agent orchestration, model calls, background jobs, or serialization APIs.

## Decisions

- Install `enterprise_knowledge_domain` as a dependency-free member of the existing uv workspace.
- Use UUIDs for entity identity and aware UTC datetimes for instants.
- Use enums for bounded states and validated code values for extensible vocabularies.
- Make records immutable unless they own required lifecycle transitions.
- Let `Document` own its immutable versions and active-version invariant.
- Use tenant-scoped ACL principal references to reject cross-tenant access rules without storage.
- Require tenant context on citations and validate it when an Evidence object is supplied.
- Block content-bearing document version access after terminal deletion.
- Defer repository-dependent cross-aggregate existence and ownership checks.

See [ADR 0002](../adr/0002-framework-independent-domain.md) and the
[domain model](../architecture/domain-model.md).

## Acceptance criteria

- All requested concepts are implemented with their stated invariants and no placeholder classes.
- Domain imports are restricted to the standard library and the domain package itself.
- Mutable input collections and structured metadata cannot bypass invariants after construction.
- Document, agent-run, and approval transitions reject invalid or repeated operations.
- Existing API tests and all new domain tests pass under strict mypy, Ruff, and repository coverage.

## Verification

On 2026-07-31, frozen dependency synchronization, formatting, Ruff, strict mypy, the complete unit
suite, frontend checks and production build, Docker Compose configuration, the domain dependency
boundary test, and Git whitespace validation all passed. The unit suite contained 55 tests and
reported 92.30% combined branch-aware coverage.
