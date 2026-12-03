# ADR-005: PostgreSQL first; Neo4j and ClickHouse only on measured need

- **Status:** accepted
- **Date:** 2026-12-03
- **Story:** ARM-1

## Context

The design dossier's stack (section 10) planned Neo4j for the network map and
ClickHouse for events from the start. Every extra database is one more component
to install, back up, upgrade and secure at every customer, against a promise of a
one-command install.

## Options considered

1. **Neo4j + ClickHouse + PostgreSQL from day one.** Cons: three databases before
   the first customer.
2. **PostgreSQL only, specialised stores when a measurement demands them.**

## Decision

Option 2. PostgreSQL holds state, inventory, doctrine, incidents and the network
map as node and edge tables. Graph computations (attack paths, nine terrains) run
in memory in `general` (NetworkX). ClickHouse (or OpenSearch) arrives when a real
customer's telemetry retention no longer fits PostgreSQL; Neo4j when in-memory
graph computation becomes the bottleneck.

## Consequences

- Base install: `hq` + PostgreSQL + NATS.
- The `telemetry` module hides its storage behind an interface, so moving to
  ClickHouse touches no other module.
- This supersedes the database choices of the design dossier, section 10.
