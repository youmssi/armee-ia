### ARM-8 — Real Linux terrain

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-2 (merged), ARM-6 (merged)  ·  **Size:** L

#### Why

The synthetic lab is a fast, honest regression gate, but the agents must be built
against the signals a production guard really sees — a real OpenSSH server, a real
database, real service logs — not an imitation that merely *speaks like* them. A
rule that scores well against a toy has only been shown to beat that toy. This story
adds a real Linux terrain beside the synthetic lab and measures the defender on it,
while keeping the millisecond synthetic gate for every pull request.

#### Decision

- A **real Linux terrain** beside the synthetic lab ([ADR-009](../adr/009-real-linux-terrain.md)):
  a real OpenSSH workstation, a real PostgreSQL treasure, a real nginx web host.
  Hosts, zones and roles come from the same `topology.json`; `--terrain real` selects
  it. The real terrain is the release benchmark, never the CI smoke.
- A **host-side telemetry reader** turns the real services' logs into the very
  `events` the synthetic services emit (`auth_ok`, `auth_fail`, `db_auth_fail`,
  `treasure_access`, `http_request`), so the reference defender, the metrics and the
  scoreboard are unchanged.
- The **intrusion is real**: the attacker brute-forces the real sshd with `sshpass`
  and pivots to the real PostgreSQL with a real `psql` run from the foothold, still
  recording the same ground truth with ATT&CK technique ids.
- A real-terrain run is compared only against a real-terrain baseline (the
  shared-scenario rule already forbids mixing terrains).

#### Behaviour

| Where | Before | After |
|---|---|---|
| lab | one synthetic terrain | + a real-Linux terrain, selected by `--terrain real` |
| services | stdlib Python imitations | real OpenSSH, real PostgreSQL, real nginx on the real terrain |
| telemetry | emitted `events` | a reader that turns real logs into the same `events` shape |
| attacker | line-protocol to imitations | real ssh brute force and a real psql pivot |
| bench | one baseline family | + a real-terrain baseline family, out of CI |

#### Acceptance criteria

- [x] The real terrain starts from `topology.json` on the isolated, internet-free
      networks of ADR-003, with no engine-specific option (Docker/Podman).
- [x] A real SSH login, a real workstation loot and a real database read happen on
      the real terrain and are turned into the bench's `events` shape by a telemetry
      reader (`bench.realterrain`).
- [x] The synthetic lab and its CI smoke are unchanged and still run in seconds.
- [x] A real-terrain baseline is recorded and compared only against a real-terrain
      baseline; the regression gate behaves as before.
- [x] Tests cover the telemetry parsers against real captured log lines and the
      generated real compose against the topology — no test needs a container engine.

#### Scope note

This story delivers the **real terrain and its host telemetry** — the guard's auth
and data signals read from real logs. Three things are deliberately left to their own
stories so this one stays reviewable and each is proven on its own:

- **MITRE Caldera** as a release-only adversary level on this terrain
  ([ADR-010](../adr/010-caldera-adversary-emulation.md)) → **ARM-8b**, the immediate
  follow-up: a pinned Caldera server and `sandcat` agents, reduced to the same
  ground-truth shape, fixture-tested, never started in CI.
- **Enforcement** of an isolation order on the real terrain (the defender detects and
  the bench times it, but nothing blocks the source yet) → the guard's reflex, ARM-7.
- **Real decoys and a legitimate-user emulator** on the real terrain (so deception and
  false-alert rate are measured there too) → a later terrain story.

#### Out of scope

- The guard that consumes this terrain's telemetry (ARM-7, Rust).
- Windows or cloud-VM terrain (a later profile).
- Assumed-breach hunting and eviction on an already-compromised terrain (ARM-9).
