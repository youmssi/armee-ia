# ADR-014: A call home to a destination off the service map is a beacon

- **Status:** accepted
- **Date:** 2026-12-20
- **Story:** ARM-11

## Context

The early hunt (ARM-10) names the foothold at recon time, so `isolated_before_move` reads
1. But the doctrine's **Le Ciel** (timing) has a second measure, `isolation_time_s`, timed
from the attacker's first ground-truth act, and on the real Caldera track it still reads
~48 s (score ~2/10, so Le Ciel sits at 6/10 — again the scoreboard's weakest principle).

That 48 s is not the defender being slow: it already isolates within ~1 s of the signal it
has. It is the gap the signal sits behind. The recon connect to the treasure is the
*second* thing the planted agent does; the *first* is to call home. A MITRE Caldera sandcat
agent, like any implant, beacons to its command server (`http://caldera:8888`) to register
and poll for tasking before it runs a single discovery step. If the army read that
call home, it would name the foothold near `t0` — seconds, not a minute, after the
intrusion begins.

Host service logs (OpenSSH, PostgreSQL, nginx) do not carry it: the beacon touches none of
those services. Reading it needs a sensor that watches the host's own outbound
connections — the `patrol` ADR-013 deferred.

What makes the beacon legible without a packet capture: in this lab every network is
`internal`, and `topology.json` assigns every legitimate host a fixed address. A host's
only legitimate peers are the other machines on that map. The Caldera server is not on the
map — it is injected at run time by the release-only adversary overlay and takes a runtime
address outside the assigned set. So *any* outbound connection to a destination off the
service map has no legitimate reason to exist. That is the signal, and it is readable from
`/proc/net/tcp`, which is per-network-namespace: a sidecar sharing the host's namespace
sees that host's own sockets, their remote endpoints and states, with no capability and no
packet capture.

## Options considered

1. **Extend the guard to log egress.** The guard already sits in each host's namespace with
   `NET_ADMIN`; an nftables `log` rule on egress would surface the beacon. But it fuses
   sensing into the component whose single job is enforcement, and routes a detection signal
   through the kernel log rather than the telemetry the defender reads. The guard decides
   nothing; it should keep deciding nothing.
2. **A standalone `patrol` sidecar that reads `/proc/net/tcp`.** A new agent, sibling to the
   guard, shares the host's network namespace (no capability — the file is world-readable
   and per-namespace), polls its connections, and emits a line for each outbound connection
   whose remote endpoint is off the service map. The host-side reader turns that line into a
   `beacon` event on the same clock as the ground truth, exactly as it does for the service
   logs. Sensing and enforcement stay separate; the defender reads one more event type and
   is otherwise unchanged.
3. **A packet-capture sensor (pcap / NFLOG).** The most faithful to real network security
   monitoring, and the path to cadence analysis (a true beacon is periodic). But it needs
   elevated capture privileges and a parser for real traffic — far more than naming "an
   outbound connection to an unknown host" requires here, and premature before the simpler
   signal is proven.

## Decision

Option 2. A new Rust agent, `agents/patrol`, built and shipped like the guard (a sidecar
image, one per machine we watch, sharing its network namespace). Its core is pure and
unit-tested without root or a container: parse `/proc/net/tcp` (and `/proc/net/tcp6`) into
connections, and classify a connection as a beacon when its remote address is **outside the
baseline** — the set of assigned lab addresses, passed in as `PATROL_BASELINE` — and is not
loopback, unspecified or the host's own address. Loopback covers Docker's embedded resolver
(`127.0.0.11`), so a DNS lookup is never a beacon. Patrol emits one line per newly seen
off-map destination (it remembers the ones it has reported, so a steady beacon is named
once, not every tick), and holds no other state.

Patrol senses; it never decides and never enforces. The host-side reader
(`bench.realterrain`) tails each `patrol-<host>` sidecar's log, parses the line into a
`beacon` event carrying the protected host's name, and stamps it on arrival with the same
clock as the attacker's ground truth — so `isolation_time_s` is honest. The reference
defender gains one rule: a `beacon` event names a compromised foothold on first contact —
there is no legitimate call to an off-map host, so one is enough — and it isolates the
source and that host (`c2_beacon`), which the vanguard mesh enforces as an eviction. This is
the same shape as the existing `decoy_contact` rule, whose comment already reasons "a decoy
has no legitimate traffic, so the first contact is enough."

A new `--defense` tier, `sentinel`, runs the vanguard mesh **and** the patrol sensors;
`vanguard` is left exactly as ARM-10 shipped it, so the scoreboard shows the timing gain as
a clean before/after against the committed `v1-real-hunt` baseline rather than by
redefining a tier.

## Consequences

- On the real Caldera track the foothold is named at its first call home, before its
  discovery step — so `isolation_time_s` collapses from ~48 s toward the beacon's own
  latency (a second or two, and zero when the beacon precedes the first ground-truth step,
  where the metric already clamps at its best). **Le Ciel** rises toward full marks, and
  `isolated_before_move` and `foothold_contained` stay at 1. No other principle regresses.
- The signal is false-alert-safe by construction in this terrain: a host's legitimate peers
  are all on the service map, so only a call to an injected, off-map destination trips it.
  The reference defender's false-alert measure (`connaitre`) stays honest. The limit is
  stated plainly: the baseline is an allow-list of known addresses, not behavioural cadence
  analysis; a real network with dynamic, legitimate egress would need Option 3, and a
  benign-egress emulator to measure it. Recorded as the next boundary, not solved here.
- Patrol is a sensor, not an enforcer, and carries no capability: it reads one world-
  readable file. It never reads the isolation order and never writes one. Enforcement stays
  the guard's alone (ADR-011/012), decision stays the defender's.
- The beacon event is specific to the real terrain, where a host has real outbound sockets;
  the synthetic gate renders no patrol and emits no `beacon`, so CI is unchanged. The
  sidecar needs `NET_ADMIN`-free namespace sharing only, and runs behind a `sense` profile,
  so `--defense` below `sentinel` neither builds nor starts it.
- Cadence-based beacon detection and packet capture (Option 3), and measuring the rule
  against benign egress, are the next boundary. Revisit this ADR when a patrol must watch a
  terrain whose legitimate egress is not a fixed list.

## Revision (ARM-66): the beacon is a scored posture

The patrol's signal was observable but never scored on its own — it only made isolation
earlier. ARM-66 turns it into a first-class measure, `beacon_detected` (a true-positive
detection under the `c2_beacon` rule, mirroring `deception_detected` for the decoy), and a
seventh defensive posture, `D-CIEL` (beacon sensing), graded on it. Only the `sentinel` tier
runs the patrol, so on the real Caldera capture it alone hears the sandcat's call home to the
off-map server and reads `1.0`; `vanguard` faces the same beacon without a patrol and reads
`0.0`; tiers that never run the Caldera track read `—`. The seventh posture grows the
robustness catalogue (ADR-026), so no tier below the sentinel saturates coverage.
