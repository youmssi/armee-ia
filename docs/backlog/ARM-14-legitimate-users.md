### ARM-14 — Legitimate users on the real terrain: a real false-alert rate

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-8 (merged), ARM-12 (merged)  ·  **Size:** M

#### Why

The real terrain proves what the army *catches* — detection, the hunt, eviction, the beacon,
deception, exhaustion — but not what it *leaves alone*. The measure for that half,
`false_alert_rate`, is already declared by the real scenarios, yet the real terrain carries
no legitimate traffic: the benign-user emulator that the synthetic lab has always run had no
real counterpart. So on the real track the false rate is a **vacuous zero** — the army
"never raises a false alert" only because there is no real employee it could wrongly
isolate. It is the single most serious gap in the measurement.

#### Decision

A legitimate-user emulator runs on the real terrain
([ADR-017](../adr/017-legitimate-users-on-the-real-terrain.md)): a real employee on real
services. It logs in to real workstations with valid accounts read from the run's world,
now and then fumbling the password once first (the everyday "lost password" slip, one
failure far below the guessing threshold), and browses the real web host — all from the
users host's address, which is not the attacker's. It writes no ground truth and no events;
its signal rides the workstations' own sshd lines, which the reader already tails. Nothing
downstream changes — no new parser, no new measure, no change to the defender or the
metrics — so `false_alert_rate` simply stops being vacuous and becomes a *proven* zero that
would rise the moment a rule overreached.

#### Behaviour

- The real terrain runs a `users` service (no compose profile, so it is up under every
  defence tier), on the workstation image, from `10.66.2.40` / `10.66.1.40`.
- Each session: a clean valid login, or — with probability `USERS_TYPO_RATE` — one wrong
  password then the right one; plus a web browse. Never the bait account, the decoy host or
  the treasure. Any target outside the lab network is refused before a packet leaves.
- With the reference defender, benign traffic raises no alert: `false_alert_rate` is a
  proven `0.0` on the real track, measured against real logins beside the intrusion.

#### Acceptance

- A failing test first: the real terrain runs no legitimate-user emulator.
- `bench.compose` renders the `users` host as a real service; the stale exclusion is gone;
  the committed `lab/real/compose.yaml` matches.
- The emulator logs in only with valid credentials and never the bait account (unit test).
- `ruff` clean, `pytest` green.
- Real-terrain proof: RR2/RR3 at `--defense reference` show benign `Accepted … from
  10.66.2.40` lines and a `false_alert_rate` of `0.0` with no benign isolation; no measured
  principle regresses.
