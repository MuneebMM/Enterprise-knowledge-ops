# Enterprise Knowledge Operations

Foundation for a production-grade, multi-tenant Enterprise Knowledge Operations Agent. The
repository starts as a modular monolith with a FastAPI service, a Next.js web shell, reserved
domain package boundaries, workers, and local infrastructure. LLM, agent-runtime, retrieval,
and authentication behavior are intentionally not implemented yet.

## Repository layout

- `apps/api/`: installable FastAPI application.
- `apps/web/`: Next.js App Router application.
- `workers/`: future asynchronous worker entry points.
- `packages/domain/`: installable, framework-independent core domain model.
- `packages/`: additional reserved capability boundaries.
- `infra/`: local Docker Compose plus reserved deployment directories.
- `docs/`: architecture decisions, security notes, task records, and evaluation guidance.
- `evals/datasets/`: versioned synthetic or redacted evaluation datasets.
- `tests/`: unit, integration, security, and evaluation suites.

See [docs/architecture/README.md](docs/architecture/README.md) for dependency rules.
The initial entity relationships and invariants are described in
[docs/architecture/domain-model.md](docs/architecture/domain-model.md).

## Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Node.js 22 and npm
- Docker with Compose v2
- GNU Make

## Setup

```bash
cp .env.example .env
uv sync --all-packages --frozen
npm ci --prefix apps/web
```

The values in `.env.example` are local placeholders. Replace them in the ignored `.env`; never
reuse them outside local development.

## Run locally

Start the backing services and API in separate terminals:

```bash
make infra-up
make run-api
npm run dev --prefix apps/web
```

The API defaults to `http://localhost:8000`, and the web app to `http://localhost:3000`.
`GET /health/live` reports process liveness. `GET /health/ready` reports application and
configuration readiness; it does not yet probe external services.

## Quality checks

```bash
make format-check
make lint
make typecheck
make test-unit
make web-check
make compose-config
```

Run `make format` to apply supported formatters and `uv run pre-commit install` to enable local
commit hooks.
