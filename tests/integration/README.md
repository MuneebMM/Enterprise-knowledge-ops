# Integration tests

Add tests here when application adapters integrate local backing services. Tests must isolate
state and identify required services explicitly.

PostgreSQL tests require `EKO_TEST_DATABASE_URL` to name a database ending in `_test`; they refuse
to use the configured developer database. `make test-integration` starts the existing Compose
PostgreSQL service, waits for readiness, creates `POSTGRES_DB_test` if absent, applies migrations,
and runs the suite. `EKO_TEST_ADMIN_DATABASE_URL` is used only to create and drop a uniquely named
database for migration lifecycle validation.
