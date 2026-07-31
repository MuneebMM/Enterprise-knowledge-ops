.PHONY: setup run-api format format-check lint typecheck test test-unit web-check compose-config infra-up infra-down check

setup:
	uv sync --all-packages --frozen
	npm ci --prefix apps/web

run-api:
	uv run uvicorn enterprise_knowledge_api.main:create_app --factory --reload --port $${API_PORT:-8000}

format:
	uv run ruff format .
	npm run format --prefix apps/web

format-check:
	uv run ruff format --check .
	npm run format:check --prefix apps/web

lint:
	uv run ruff check .
	npm run lint --prefix apps/web

typecheck:
	uv run mypy apps/api/src packages/domain/src tests
	npm run typecheck --prefix apps/web

test-unit:
	uv run pytest tests/unit --cov --cov-report=term-missing

test: test-unit

web-check:
	npm run format:check --prefix apps/web
	npm run lint --prefix apps/web
	npm run typecheck --prefix apps/web
	npm run build --prefix apps/web

compose-config:
	docker compose --env-file .env -f infra/docker/compose.yml config --quiet

infra-up:
	docker compose --env-file .env -f infra/docker/compose.yml up -d

infra-down:
	docker compose --env-file .env -f infra/docker/compose.yml down

check: format-check lint typecheck test-unit web-check compose-config
