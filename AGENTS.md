# Repository Guidelines

## Structure and Boundaries

The installable FastAPI service lives in `apps/api/src/enterprise_knowledge_api`; its HTTP layer
must delegate future business behavior to framework-independent packages under `packages/`.
The installable pure-Python domain model lives in
`packages/domain/src/enterprise_knowledge_domain` and must remain free of framework, persistence,
or provider dependencies.
Application-facing repository ports live in `packages/application`; SQLAlchemy models, mappings,
repositories, and unit-of-work implementations live in `packages/persistence`. ORM objects and raw
sessions must not cross that boundary. Every tenant-owned query requires an explicit tenant UUID,
and schema changes are applied only through Alembic.
The Next.js app is in `apps/web`, workers belong in `workers`, and local services live under
`infra/docker`. Keep tests grouped by intent in `tests/unit`, `tests/integration`,
`tests/security`, and `tests/evals`. Never import FastAPI into domain code or provider SDKs
directly into domain interfaces.

## Development Commands

Copy `.env.example` to the ignored `.env`, then run `make setup`. Use `make run-api` for the API
and `npm run dev --prefix apps/web` for the frontend. `make infra-up` starts PostgreSQL/pgvector,
Redis, OpenSearch, and MinIO; `make infra-down` stops them.

Before review, run `make format-check`, `make lint`, `make typecheck`, `make test-unit`,
`make test-integration`, `make web-check`, and `make compose-config`. Use `make format` to apply formatting. Python is
3.12, managed by `uv`, formatted and linted by Ruff, and checked with strict mypy. TypeScript is
strict and checked with ESLint and Prettier.

## Style and Tests

Use four spaces in Python and two spaces in JSON, YAML, and TypeScript. Prefer explicit,
domain-oriented names and fully typed interfaces. Do not suppress type errors without a nearby
explanation. Tests use `test_<behavior>` names and must cover observable behavior, including
failure paths; never add placeholder assertions. External systems, clocks, and credentials must
be isolated behind fixtures or interfaces.

## Commits and Reviews

Use short imperative commit subjects, such as `Add API health checks`. Keep pull requests focused
and include purpose, testing evidence, linked issues, and screenshots for visible web changes.
Call out configuration, migration, tenancy, and security effects explicitly.

## Security

Never commit `.env`, credentials, tokens, customer documents, production exports, or Terraform
state. Use synthetic or redacted fixtures. Do not add fake authentication: security boundaries
must either be real or explicitly deferred in an ADR or task record.
