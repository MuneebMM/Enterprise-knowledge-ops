# Local infrastructure

Copy `.env.example` to `.env`, replace its local placeholder passwords, and run `make infra-up`.
All published ports bind to loopback. Inspect service health with
`docker compose --env-file .env -f infra/docker/compose.yml ps`.

OpenSearch security is disabled for local development only. This configuration must not be used
as a deployment manifest. `make infra-down` preserves named volumes; add `--volumes` manually
only when intentionally discarding all local data.

