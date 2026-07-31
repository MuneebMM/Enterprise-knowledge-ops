# ADR 0001: Begin with a modular monolith

- Status: Accepted
- Date: 2026-07-31

## Context

The product needs strong tenant and provider boundaries, but its workflows and operational load
are not yet proven. Independent services would add deployment and consistency costs prematurely.

## Decision

Begin with one FastAPI deployment and separately runnable workers. Keep domain and capability
code independent of FastAPI, use async persistence interfaces, and place provider SDKs behind
owned interfaces. Reserved package directories are documentation boundaries until real behavior
justifies installable packages.

## Consequences

Development and transactions remain simple. Boundaries require review discipline rather than
network enforcement. A capability may be extracted only after ownership, scaling, or isolation
needs are demonstrated.

