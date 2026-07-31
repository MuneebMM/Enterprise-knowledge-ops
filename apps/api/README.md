# API application

Run the service from the repository root with `make run-api`. The application factory validates
settings before serving traffic. It exposes `/health/live`, `/health/ready`, and OpenAPI docs.

Readiness currently means that configuration and application initialization succeeded. External
dependency probes will be added with the integrations that own those dependencies.

