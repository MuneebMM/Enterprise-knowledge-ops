# Security baseline

Tenant identity and authorization are not implemented. No route may imply otherwise. Future data
access must require an explicit tenant context at every application and persistence boundary.

Never commit secrets, tokens, customer documents, production exports, or Terraform state. Use
ignored local environment files and synthetic or redacted test data. The local Compose stack is
loopback-only; its disabled OpenSearch security is forbidden in deployed environments. Log
correlation identifiers, not sensitive payloads or credentials.

