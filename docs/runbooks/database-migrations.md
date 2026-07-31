# Database migration runbook

Database schema changes are never applied at application startup. Configure `EKO_DATABASE_URL`
with a `postgresql+psycopg://` URL, then use:

```bash
make db-current
make db-upgrade
make db-downgrade
make db-revision MESSAGE="Add explicit schema change"
```

Review every generated revision. Remove unrelated changes, give constraints deterministic names,
check table/FK order, and implement downgrade before review. Never point development or test
migration commands at production.

For a release, record `alembic current`, take the operational backup required by the deployment
environment, run `alembic upgrade head`, and confirm `alembic current` reports the intended head.
Downgrade only after evaluating whether the revision destroys or transforms data. The initial
revision supports downgrade to base for empty/test databases.

To validate the complete initial lifecycle, use an isolated database whose name ends in `_test`:

```bash
EKO_DATABASE_URL="$EKO_TEST_DATABASE_URL" uv run alembic upgrade head
EKO_DATABASE_URL="$EKO_TEST_DATABASE_URL" uv run alembic downgrade base
EKO_DATABASE_URL="$EKO_TEST_DATABASE_URL" uv run alembic upgrade head
```
