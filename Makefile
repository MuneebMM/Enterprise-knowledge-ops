.PHONY: setup run-api format format-check lint typecheck test test-unit test-integration \
	db-upgrade db-downgrade db-current db-revision test-db-ready test-db-create \
	web-check compose-config infra-up infra-down check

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
	uv run mypy apps/api/src packages tests
	npm run typecheck --prefix apps/web

test-unit:
	uv run pytest tests/unit --cov --cov-report=term-missing

test-db-ready:
	docker compose --env-file .env -f infra/docker/compose.yml up -d --wait --wait-timeout 60 postgres

test-db-create: test-db-ready
	docker compose --env-file .env -f infra/docker/compose.yml exec -T postgres sh -eu -c 'psql -U "$$POSTGRES_USER" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = '\''$${POSTGRES_DB}_test'\''" | grep -q 1 || createdb -U "$$POSTGRES_USER" "$${POSTGRES_DB}_test"'

test-integration: test-db-create
	set -a; . ./.env; set +a; EKO_DATABASE_URL="$$EKO_TEST_DATABASE_URL" uv run alembic upgrade head
	set -a; . ./.env; set +a; uv run pytest tests/integration -m integration --cov=enterprise_knowledge_persistence --cov-report=term-missing --cov-fail-under=0

db-upgrade:
	uv run alembic upgrade head

db-downgrade:
	uv run alembic downgrade -1

db-current:
	uv run alembic current

db-revision:
	test -n "$(MESSAGE)" || (echo "MESSAGE is required"; exit 2)
	uv run alembic revision --autogenerate -m "$(MESSAGE)"

test: test-unit test-integration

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
