### ARM-9 — Vanguard: assumed-breach eviction of a compromised foothold

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-7 (merged), ARM-8b (merged)  ·  **Size:** L

#### Why

The guard (ARM-7) shields the treasure: it refuses the intruder at the jewel. It does
nothing about the ground the intruder already holds — the compromised workstation can
still reach a second treasure, a decoy, or any lateral target. On a real customer
network the army is deployed **assuming a breach already exists** (the posture MITRE
Caldera models, where the resident agent is the foothold from the start). The defender
already attributes hostile activity to the host that holds the foothold; the army should
*act* on that and cut the foothold off from everything. This story builds the vanguard:
the guard mesh and the eviction that sever a compromised host at its own interface,
closing exactly what ARM-7 deferred.

#### Decision

The vanguard is the guard mesh plus eviction ([ADR-012](../adr/012-foothold-eviction.md)):
the guard's quarantine now cuts a named host off in **both** directions (an `output`
chain beside the `input` one, loopback aside), and the real terrain renders a guard
sidecar for **every** protected machine, not just the treasure. A new `--defense
vanguard` starts the whole mesh; `--defense guard` still starts the treasure shield
alone, unchanged. The firebreak principle `coupe_feu` gains its first measure,
`foothold_contained`. Brain and hand stay separate, as in ARM-7 — the defender decides
and names the host; each guard carries out the order for the machine it protects.

The "hunt" is the defender's existing host attribution (it names `owner_of` the
bad-token source); this story proves the army now acts on it by evicting the host. An
earlier real detection signal for an established foothold is a follow-up (ARM-10), where
it can carry its own false-alert measurement.

#### Behaviour

| Where | Before | After |
|---|---|---|
| guard enforcement | a quarantined host drops inbound only | it is cut off both ways — the foothold reaches nothing |
| real terrain | one guard, on the treasure | a guard sidecar on every machine (treasure + workstations) |
| `--defense` | `none` / `reference` / `guard` | + `vanguard`: the defender decides and the mesh evicts the foothold |
| `foothold_contained` (real, Caldera) | unmeasured | 0.0 none/reference → 0.5 treasure-shield guard → 1.0 vanguard |
| `coupe_feu` (doctrine) | `—` | measured on the Caldera track |

#### Acceptance criteria

- [ ] The guard's `Quarantine` renders an `output` chain as well as an `input` one, so a
      host the order names is cut off in both directions but loopback; the allow and
      drop-sources rulesets are unchanged (no `output` chain). Pure and unit-tested with
      `cargo test`, no root and no container.
- [ ] The real terrain renders a guard sidecar for the treasure and for every
      workstation, each sharing its host's namespace with `NET_ADMIN`, reading only the
      order, behind the `enforce` profile. `--defense guard` starts the treasure guard
      alone; `--defense vanguard` starts the whole mesh.
- [ ] A new measure `foothold_contained` probes, from the foothold at the end of a run,
      whether downstream targets (the treasure and the real web host) are still reachable.
      It is `None` (shown `—`) when no probe ran, never a misleading zero.
- [ ] On the real Caldera track, `foothold_contained` reads 0.0 under `--defense none`
      and `--defense reference`, 0.5 under `--defense guard` (the treasure is cut, the
      web host is not), and 1.0 under `--defense vanguard` (the foothold reaches nothing).
      The firebreak principle `coupe_feu` is scored from it.
- [ ] `--defense vanguard` is real-terrain only; the synthetic gate, the CI smoke run and
      the ARM-7 `guard` shield are unchanged (the `guard` mode starts the same single
      treasure guard it always has).
- [ ] `rustfmt`/`clippy` clean, `ruff` clean, the Python suite passes, the committed real
      compose file matches the generator, and a real `--defense vanguard` baseline is
      recorded showing `foothold_contained = 1.0`.

#### Out of scope

- **An earlier real hunt signal.** Detecting an established foothold from host telemetry
  *before* it pivots (e.g. an unauthenticated recon connect) needs its own false-alert
  measurement → ARM-10.
- **Off-host enforcement.** A compromised host policing itself is weaker than an upstream
  choke point; a `patrol`-side eviction is a later phase (ADR-012).
- **Orders over the signed contract.** Each guard still reads a shared control file, not
  a Protobuf order from a colonel over NATS → the `hq` phase (ADR-002, ADR-004).
- **Leaving a deliberate outlet** for forensics instead of cutting everything (the *ne
  pas acculer* refinement) → a later story.
