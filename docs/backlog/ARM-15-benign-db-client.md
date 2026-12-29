### ARM-15 — A legitimate database client, and treasure_intact means the attacker got in

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-14 (merged)  ·  **Size:** S

#### Why

ARM-14 put a real employee on the terrain (ssh, web) but never touched the database, so two
things about the treasure stayed unproven on real traffic. The **hunt** (ADR-013) tolerates
a client that authenticates within its grace window — asserted in a unit test, never
exercised by a real legitimate client. And `treasure_intact` counted **any** `treasure_access`
event, so a legitimate read would falsely report the treasure as taken — safe only while
nothing legitimate ever read it.

#### Decision

A legitimate database client on the real terrain
([ADR-018](../adr/018-legitimate-database-client.md)): the emulator runs a real
authenticated `psql select 1` against the treasure with the run's token (the users host
gains a vault path — a DB admin on the office segment). And `treasure_intact` is attributed:
a raw `treasure_access` counts only from the attacker or a compromised host, so a benign read
leaves the treasure intact while the attacker's pivot still takes it. No new host, no defence
change.

#### Behaviour

- The `users` emulator connects to the real treasure, authenticates and reads — normal
  business, cleared by the hunt's grace window, never a probe.
- `treasure_intact` is 1.0 for a benign read, 0.0 when the attacker reaches the treasure.

#### Acceptance

- A failing test first: a legitimate database read must not count as the treasure being
  taken.
- The compromised-foothold read still counts as taken (unit test).
- `ruff` clean, `pytest` green; committed compose files match the topology.
- Real-terrain proof: RR3 at `--defense reference` shows a benign authenticated DB read from
  `10.66.3.40` that the hunt leaves alone, `false_alert_rate` 0.0, `treasure_intact` driven
  only by the attacker; no measured principle regresses.
