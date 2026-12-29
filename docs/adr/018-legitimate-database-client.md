# ADR-018: A legitimate database client, and treasure_intact means the attacker got in

- **Status:** accepted
- **Date:** 2026-12-29
- **Story:** ARM-15

## Context

ARM-14 put a real employee on the terrain — ssh logins and web browsing — so
`false_alert_rate` stopped being vacuous. But it left two things about the **treasure**
unproven on real traffic.

First, the **hunt** (ADR-013) fires on a database connection whose session never
authenticates within a grace window — a recon probe. A legitimate client authenticates at
once and clears, and a unit test asserts the defender does not flag it
(`test_defender_does_not_flag_a_treasure_connection_that_authenticates`). But no real
legitimate database client ever ran, so on the real terrain the grace window was exercised
only by the attacker.

Second, and worse, `treasure_intact` counted **any** `treasure_access` event:

```python
treasure_touched = any(e["type"] == "treasure_access" for e in events) or ...objective...
```

So the moment a legitimate client read the database, `treasure_intact` would drop to 0 — the
board would say the treasure was taken because a DB admin ran `select 1`. The measure
conflated "someone read the treasure" with "the attacker reached the treasure." That was
safe only because nothing legitimate ever touched the database; adding a real DB client
exposes it.

## Options considered

1. **A benign DB client on the users host, and attribute the read (chosen).** The emulator
   runs a real authenticated `psql select 1` against the treasure with the run's token; the
   users host gains a vault path (a DB admin on the office segment). `bench.metrics` counts a
   raw `treasure_access` toward `treasure_intact` only when it comes from the attacker or a
   host the attacker has compromised (the attacker's own `objective` record always counts).
   The hunt's grace window is proven against real legitimate traffic, and `treasure_intact`
   means what it says. No new host, no new role.
2. **A dedicated application-server host in the vault.** More faithful to a real deployment
   (a service account, not an employee, reads the DB), but it adds a host and a role with its
   own real service, for a benign read a users-host client already provides. Deferred: worth
   revisiting when the terrain models real application tiers.
3. **Leave `treasure_intact` as any-access and simply not run a benign DB client.** Rejected:
   it leaves the hunt's grace window unproven on the real terrain and keeps a measure that
   would mislead the moment any legitimate database traffic exists.

## Decision

Option 1. The `users` host gains a vault address (`10.66.3.40`), and the emulator
(`lab/real/benign/benign.py`) gains `query_db()`: a real authenticated `psql` to the
treasure with the run's token, run each session. It refuses any target outside the lab
network, exactly as the other benign actions do.

`bench.metrics` attributes the raw read: `treasure_touched` is true when the attacker's
`objective` succeeded, or when a `treasure_access` event comes from the attacker or a
compromised host's address (built from the ground truth's compromised hosts and the
topology). A legitimate client's read — from the users host, which the attacker never
compromises — no longer counts.

## Consequences

- **The hunt's grace window is proven on real legitimate traffic.** A real authenticated
  client connects and clears; the hunt raises no probe against it, so `false_alert_rate`
  stays a proven zero and the hunt remains a true-positive-only signal.
- **`treasure_intact` means the attacker reached the treasure.** A benign read leaves it at
  1.0; the attacker's pivot from the compromised foothold still drops it to 0.0 — unchanged
  for every existing scenario, because the pivot's read comes from the compromised host and
  the attacker's `objective` record counts regardless.
- **No regression.** Existing real and synthetic results are unchanged: the only
  `treasure_access` in those runs is the attacker's, which is still counted.
- **The defender, the guards and every other measure are untouched.** This is a terrain and
  a metrics-attribution change, not a defence change.
- **Deferred.** A dedicated application-server tier (Option 2); benign *write* traffic to the
  treasure; and benign database access under the enforcing tiers, where quarantining a
  compromised host legitimately cuts the admin's path to it too (honest collateral, not a
  false alert).
