# ADR-031: the général's orders reach the guards through a command file

- **Status:** accepted
- **Date:** 2026-12-31
- **Story:** ARM-85

## Context

ARM-84 (ADR-030) gave the général a command loop in the terminal, but an order that ran was only
recorded on hq's board: no guard acted on it. The guards (ADR-011, ADR-012) enforce one isolation
order, `/control/isolated.json`, which the defender rewrites whole from its own state each time it
isolates something. An order also named no machine: "isolate the zone" did not say which zone.

## Options considered

1. **The général writes into the defender's file.** Cons: the defender rewrites the file whole and
   would erase the général's orders; two writers on one file race.
2. **A second file the guard reads too** — the général writes `/control/command.json` in the same
   shape; each guard enforces the union of both. Pros: each writer owns its file; the guard's
   logic (order → enforcement → ruleset) is unchanged; a guard with no général runs as before.
   Cons: one more optional setting on the guard.
3. **Orders over hq to the guards** (the signed contract, a later phase). The right long-term
   channel, but the guards do not speak to hq yet.

## Decision

Option 2.

- **Orders name their target.** `orders.yaml` gives each order a `target`: a `host` or a `zone` of
  the topology, or none for a report. A strategy item is `order:target`. An unknown target, a
  missing one, or one the order does not take is dropped and reported.
- **The translation is pure and comes from the topology.** Containing a host isolates the host
  and its addresses; isolating a zone isolates every host with an address in that zone, by that
  address. Nothing is written by hand.
- **The général keeps its own file.** Each order that may run (autopilot, or approved) adds to
  `command.json`, written whole and atomically. Rejected or unapproved orders never touch it.
- **The guard enforces the union.** `GUARD_COMMAND_FILE` (optional) names the général's file; the
  guard merges it with the defender's order, sorted and de-duplicated, then renders as before.
- **The prompt shows the effect.** An escalated order lists the hosts the guards would cut off,
  so the général approves what will actually happen.
- **Fail closed.** If the file cannot be written, the order is reported "non exécuté".

## Consequences

- An approved order changes the packet filter of every guarded machine on the real terrain,
  next to the defender's reflexes.
- The général's file only grows during a session: lifting an isolation is a later story
  (an explicit release order, also gated).
- Isolating the treasure's own zone quarantines the treasure: safe, but it stops the service.
  The prompt names it, and the order is a manoeuvre that waits for a human.
- Moving the channel to hq and the signed contract replaces the file later without changing the
  translation.
