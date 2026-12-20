# ADR-013: An unauthenticated connection to the treasure is a hunt signal

- **Status:** accepted
- **Date:** 2026-12-20
- **Story:** ARM-10

## Context

The vanguard (ARM-9) evicts a compromised foothold — but only once the defender has a
reason to name it, and today that reason is the bad-token pivot: the defender reads
`password authentication failed` on the real PostgreSQL and isolates the source. By then
the intruder has already *reached* the treasure's port and begun its lateral move, so
`isolated_before_move` reads 0 and the doctrine's **Le Ciel** (timing) score — the
measured principle the last report flagged as weakest — stays low.

A MITRE Caldera operation, like a real intrusion, scans before it pivots: its first act
is an unauthenticated TCP connect to the treasure's port (discovery, T1046). If the army
read *that*, it could name and evict the foothold before the lateral move.

What the real PostgreSQL actually logs (verified on `postgres:16-alpine`, `log_connections=on`,
prefix `%m [%p] %h`):

- a bare TCP connect (the recon probe, and `pg_isready`'s TCP check) logs exactly one line,
  `[pid] host LOG: connection received: host=…`, and nothing more — no startup packet, no
  auth;
- a real login — legitimate or the attacker's pivot — logs `connection received` and then,
  under the **same pid**, either `connection authorized` or `password authentication failed`.

So the distinguishing mark of a probe is a connection whose backend **pid never
authenticates**. A legitimate client always sends a startup packet and authenticates, so
correlating by pid never flags it — the signal stays false-alert-safe even once the real
terrain carries benign database traffic (which it does not yet).

## Options considered

1. **Treat any remote `connection received` as a probe.** Simple, single-line. But it also
   fires on the first line of every legitimate login, so it is only "safe" while the real
   terrain has no benign database traffic — a trap for the day it does.
2. **Correlate by pid: a `connection received` whose pid never authenticates is a probe.**
   The parser carries the pid; the defender holds the connection pending and, if no
   `connection authorized` / `password authentication failed` arrives for that pid within a
   short grace window, raises the probe. A login resolves its pid in milliseconds and is
   never flagged. Needs the defender to hold a little state and sweep on a timer.
3. **Detect the beacon / C2 instead.** Hunt the agent's command-and-control traffic rather
   than its touch of the treasure. Far more faithful to real hunting, but it needs a network
   sensor the project does not have yet (`patrol`), and host logs do not carry it.

## Decision

Option 2. The real-terrain telemetry carries the PostgreSQL backend pid on every
connection event. The reference defender holds each `connection received` pending by pid;
when the same pid authenticates (either outcome) the pending entry is cleared and the
existing rules handle it. A pid still pending after `DEFENDER_PROBE_GRACE_S` is a bare
probe: the defender isolates its source and names the host that owns it (`owner_of`), rule
`treasure_probe` — the same decision the pivot would have triggered, taken a step earlier.

The grace window is shorter than the gap a kill chain leaves between its recon and its
pivot (seconds, over the agent's beacons) and far longer than a login's
received-to-authorized gap (milliseconds), so the probe is raised after the recon and
before the move.

This is a detection rule, not an architecture change: it adds no new unit, contract or
terrain. It is recorded here because "an unauthenticated connection is hostile" is a
non-obvious call with false-alert consequences that a future reader will want explained.

## Consequences

- On the real Caldera track the foothold is named at recon time: `isolated_before_move`
  reads 1 where it read 0, and isolation is timed from the scan, so **Le Ciel** rises — the
  principle the scoreboard asked to improve next. Under `--defense vanguard` the earlier
  decision also means the foothold is evicted before it pivots.
- The signal is false-alert-safe by construction: a pid that authenticates is never
  flagged, so a legitimate database client — once the terrain has one — does not trip it.
  The reference defender's own false-alert measurement (`connaitre`) stays honest.
- The defender gains a little state (connections pending by pid) and a timed sweep. It
  needs one new setting, `DEFENDER_PROBE_GRACE_S`.
- The signal is specific to the real terrain, where PostgreSQL logs the connection; the
  synthetic gate emits no such event, so it is unchanged. Detecting an established foothold
  by its beacon / C2, and measuring this against real benign database load, are later
  stories (a `patrol` sensor and a benign-traffic emulator). Revisit this ADR when either
  arrives.
