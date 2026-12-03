# ADR-002: `hq` is a Go modular monolith; `general` is a separate unit

- **Status:** accepted
- **Date:** 2026-12-03
- **Story:** ARM-1

## Context

The backend is the headquarters: enrolment, inventory, telemetry ingestion,
doctrine distribution, orders, incidents, shared intelligence, customers. It must
install with one command at a bank or a hospital (often without cloud, under
DORA), and also run multi-tenant in our cloud. The strategist (`general`) needs
Python, models and sometimes a GPU.

## Options considered

1. **Microservices from day one.** Cons: a dozen services to deploy, secure and
   monitor at every customer, for four people; each extra network service is more
   attack surface for a security product.
2. **A monolith without boundaries.** Pros: fast at first. Cons: impossible to
   split later.
3. **A modular monolith, plus separate units only where the runtime or load
   differs.**

## Decision

Option 3. `hq` is one Go binary split into modules (`identity`, `fleet`,
`telemetry`, `doctrine`, `orders`, `incidents`, `intel`, `tenancy`, `api`). The
same binary runs in the `hq` role or the `colonel` role.

Separate units, because their runtime or load differs:

- the agents (`guard`, `patrol`, `decoys`), which run on protected machines;
- `general` (Python), which `hq` calls over gRPC. It is optional: without it, `hq`
  and the colonels defend with the rule-based doctrine.

Module rules: each module exposes an `api` package and keeps the rest `internal`;
one PostgreSQL schema per module, no cross-schema join; cross-module side effects
go through internal events. An architecture check in CI fails on a forbidden import.

## Consequences

- Base install: `hq` + PostgreSQL + NATS.
- A module that outgrows the process (likely `telemetry`) can be extracted without
  a rewrite, because its boundary already exists.
- The boundary check is the condition of this decision: without it in CI, this
  ADR does not hold.
- Revisit when one module needs independent scaling measured in production.
