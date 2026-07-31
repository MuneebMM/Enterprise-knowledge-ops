# ADR 0002: Keep the core domain independent of frameworks and persistence

- Status: Accepted
- Date: 2026-07-31

## Context

Enterprise Knowledge Operations needs a shared business vocabulary for HTTP delivery, workers,
and future application capabilities. Coupling that vocabulary to FastAPI, Pydantic, an ORM,
storage products, or an agent framework would make business invariants depend on deployment and
provider choices. It would also allow transport validation or database behavior to substitute for
domain validation.

## Decision

Maintain the core model as the installable `enterprise_knowledge_domain` package using standard
library types. Entities enforce their invariants directly; bounded states use enums, immutable
records use frozen dataclasses, and lifecycle aggregates expose explicit transition methods.
Transport schemas, persistence mappings, authorization evaluation, retrieval, and orchestration
adapt to this model from outside the package.

Cross-aggregate references retain explicit tenant context but are not resolved inside the domain
package. Source ACL principal references carry tenant identity themselves because cross-tenant
principals must be rejected without a repository lookup.

## Consequences

The domain package is independently testable and reusable by delivery mechanisms and workers.
Adapters will require explicit mapping code, and later application services must validate
cross-aggregate references against repositories. Framework conveniences and serialization are
intentionally unavailable inside the domain boundary.
