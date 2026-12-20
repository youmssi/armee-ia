### ARM-11 — Patrol: catch the foothold's call home before it even scans

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-8 (merged), ARM-8b (merged), ARM-9 (merged), ARM-10 (merged)  ·  **Size:** L

#### Why

The early hunt (ARM-10) names the foothold at recon time, so `isolated_before_move` is 1.
But **Le Ciel** (timing) has a second measure, `isolation_time_s`, and on the real Caldera
track it still reads ~48 s — so Le Ciel sits at 6/10, again the scoreboard's weakest
principle. That 48 s is not the defender being slow (it isolates within ~1 s of its
signal): it is the gap the signal sits behind. The recon connect is the *second* thing a
planted agent does; the *first* is to **call home**. A Caldera sandcat agent beacons to its
command server to register and poll for tasking before it runs a single discovery step. If
the army reads that call home, it names the foothold near `t0` — seconds, not a minute,
after the intrusion begins.

#### Decision

A call home to a destination off the service map is a beacon
([ADR-014](../adr/014-patrol-beacon-sensor.md)). Host service logs do not carry it, so a new
sensor does: `agents/patrol`, a Rust sidecar sibling to the guard. It shares a host's network
namespace (no capability — `/proc/net/tcp` is world-readable and per-namespace), polls that
namespace's connections, and emits a line for each outbound connection whose remote address
is **outside the baseline** of assigned lab addresses (and not loopback or the host itself).
Every legitimate peer is on the service map; the Caldera server is injected at run time and
is not, so only the call home trips it — false-alert-safe by construction, like ARM-10's
pid correlation. The host-side reader turns the line into a `beacon` event on the ground
truth's clock, and the reference defender isolates the foothold on first contact
(`c2_beacon`) — one is enough, exactly as for a decoy touch — which the vanguard mesh
enforces as an eviction. A new `--defense sentinel` tier runs the vanguard mesh **and** the
patrol sensors; `vanguard` is left as ARM-10 shipped it, so the gain shows as a clean
before/after.

#### Behaviour

| Where | Before | After |
|---|---|---|
| sensing | host service logs only (ssh, pg, nginx) | + `patrol` watches each host's outbound connections |
| real-terrain telemetry | `auth_*`, `db_*`, `treasure_access`, `http_request` | + `beacon` (an off-map outbound connection) |
| reference defender | names the foothold at recon (ARM-10) | + names it at its first call home, before recon (`c2_beacon`) |
| `isolation_time_s` (real Caldera) | ~48 s (named at recon) | collapses toward the beacon's latency (named at `t0`) |
| `Le Ciel` (doctrine) | 6/10 | rises toward full marks |
| defense tiers | none / reference / guard / vanguard | + `sentinel` = vanguard mesh + patrol sensing |

#### Acceptance criteria

- [ ] `agents/patrol` is a workspace member with a pure, root-free, container-free core:
      `/proc/net/tcp` + `/proc/net/tcp6` parsing and a beacon classifier (off-map remote =
      beacon; loopback, unspecified and the host's own addresses are never beacons), unit-
      tested; `main` reads `PATROL_HOST`, `PATROL_BASELINE`, `PATROL_POLL_S` from the
      environment; no `unsafe`, no `unwrap()` outside tests; `cargo fmt`/`clippy`/`test` green.
- [ ] Patrol emits one line per newly seen off-map destination (a steady beacon is named
      once, not every tick) and holds no other state; it never reads or writes the isolation
      order.
- [ ] `bench.realterrain` parses a patrol line into `{"type":"beacon", host, dst, dport}`,
      tails each `patrol-<host>` sidecar, and stamps the event on arrival with the ground
      truth's clock; a line from a host is attributed to that host.
- [ ] The reference defender isolates the source and its host on the first `beacon`
      (`c2_beacon`); an off-map connection that never happens raises nothing, and no existing
      rule changes.
- [ ] `compose.py` renders a `patrol-<host>` sidecar per workstation behind a `sense`
      profile (namespace-shared, no caps, baseline from the topology); both committed compose
      files match the generator; `PATROL_POLL_S` is documented in `.env.example`.
- [ ] `--defense sentinel` starts the vanguard mesh and the patrol sensors; `--defense
      vanguard` is unchanged and starts no patrol.
- [ ] `ruff` clean, the Python suite passes (new parser and defender unit tests, run in CI
      without a container), and a real baseline under `--defense sentinel` records
      `isolation_time_s` far below the ARM-10 vanguard baseline (48.56 s) with
      `treasure_intact = 1` and `foothold_contained = 1`.

#### Out of scope

- **Cadence / packet-capture beacon detection.** A true beacon is periodic; naming it by its
  period, or by its packets (pcap / NFLOG), is more faithful than "an outbound connection to
  an off-map host" but needs capture privileges and a traffic parser — a later story
  ([ADR-014](../adr/014-patrol-beacon-sensor.md), Option 3).
- **Measuring the rule against benign egress.** The real terrain has no legitimate outbound
  traffic yet; a benign-egress emulator, and the cadence analysis it would require, come with
  it.
- **A synthetic beacon signal.** The synthetic gate renders no patrol and emits no `beacon`;
  this sensor is real-terrain only.
- **Patrol enforcing anything.** Patrol senses; the guard enforces and the defender decides.
