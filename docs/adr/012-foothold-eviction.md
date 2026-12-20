# ADR-012: The vanguard evicts a compromised foothold at its own interface

- **Status:** accepted
- **Date:** 2026-12-20
- **Story:** ARM-9

## Context

ARM-7 ([ADR-011](011-guard-enforcement-model.md)) built the first guard: a sidecar on
the treasure that drops inbound from every isolated source, closing `treasure_intact`.
It deliberately left two things for ARM-9: **severing a compromised host at its own
interface** (foothold-side enforcement) and **assumed-breach eviction**.

The treasure shield answers "keep the intruder out of the jewel". It does not answer
"get the intruder off the ground he already holds". On a real customer network the army
is deployed assuming a breach may already exist — the industry-standard posture that
MITRE Caldera already models on our real terrain, where the `sandcat` agent *is* the
resident foothold from the operation's start. Once the defender attributes hostile
activity to the host that holds the foothold (it already writes that host into the
order, `owner_of` the bad-token source), the army should **act on that**: cut the
foothold off from everything, not merely refuse it at one treasure.

The forces at play:

- A treasure shield protects one machine's inbound. It does nothing about the foothold
  reaching a second treasure, a decoy, or a lateral target. Containment needs the
  compromised host cut off at **its own** interface, in **both** directions.
- The decision already exists and names the host. Eviction should carry it out, not
  re-derive it — brain and hand stay separate, as in ARM-7.
- The guard is already generic: `enforcement_for` returns `Quarantine` whenever the
  order names the host a guard protects. What was missing was teeth — `Quarantine`
  dropped ingress only — and a guard on the machines that hold footholds, not just on
  the treasure.
- "A guard on each machine" is the product's design (AGENTS.md §2). ARM-7 proved one
  guard; the natural next step is the mesh.

## Options considered

1. **Evict at the foothold: a guard on every machine, quarantine cuts both ways.**
   Extend the guard's `Quarantine` to drop egress as well as ingress (loopback aside),
   and render a guard sidecar for every protected machine (the treasure and each
   workstation). When the order names a host, its own guard severs it. Pros: faithful to
   "a guard on each machine"; containment is general (the foothold reaches *nothing*,
   measured directly); additive — a new `--defense vanguard` mode leaves the ARM-7
   `guard` shield exactly as proven. Cons: a compromised host policing itself is a weaker
   guarantee than an upstream choke point (the intruder could race to kill the guard);
   more sidecars to run on the release-only terrain.
2. **Evict upstream at a network choke point (a patrol/router).** A separate network
   agent drops the foothold's traffic where it cannot be touched by the host's owner.
   Pros: the enforcing point is not the compromised machine. Cons: there is no such agent
   yet (`patrol` is a later phase); it cannot sever intra-segment traffic the choke point
   never sees; far more than this story needs.
3. **Do nothing beyond the treasure shield.** Containment stays "keep them out of the
   jewel". Cons: leaves exactly what ARM-7 deferred undone; the firebreak principle
   (`coupe_feu`) stays unmeasured.

## Decision

Option 1. The **vanguard** is the guard mesh plus eviction:

- The guard's `Quarantine` now renders an `output` chain beside the `input` one, so a
  host the order names is cut off in both directions (loopback aside). This is what
  *evicts* a foothold: the attacker resident there can no longer reach the treasure, a
  decoy, or anywhere else. Ingress-only enforcements (allow, drop-sources) are unchanged
  — byte-for-byte the ruleset the treasure shield has always applied.
- The real terrain renders a guard sidecar for **every** protected machine (the treasure
  and each workstation), all behind the `enforce` profile. A new `--defense vanguard`
  starts the whole mesh; `--defense guard` still starts the treasure guard alone.
- A new measure, `foothold_contained`, probes from the foothold at the end of a run
  whether downstream targets are still reachable. It lights the firebreak principle
  `coupe_feu` (Art. XII) and climbs `none`/`reference` 0.0 → treasure-shield `guard` 0.5
  → `vanguard` 1.0, the same honest before/after `treasure_intact` already uses.

Brain and hand stay separate, as in ADR-011: the defender decides and names the host;
each guard carries out the order for the machine it protects.

## Consequences

- An identified foothold is cut off from the whole network, not merely refused at the
  treasure: under `--defense vanguard` the compromised workstation reaches nothing, so
  `foothold_contained` reads 1.0 where the treasure shield alone reads 0.5.
- The firebreak principle `coupe_feu` gains its first measurement, on the release-only
  Caldera track where the assumed-breach foothold is modelled.
- The guard binary is unchanged in shape: the same agent, told which machine it is by
  `GUARD_HOST`, both shields the treasure and evicts a foothold. The only enforcement
  change is pure and unit-tested (the `Quarantine` ruleset).
- Enforcing on the compromised host itself is a weaker guarantee than an upstream choke
  point: a sufficiently fast intruder could kill its guard before the order lands. An
  upstream `patrol`-side eviction, and taking orders from a colonel over the signed
  contract rather than a shared file, remain later stories. Revisit this ADR when a
  network agent can enforce off-host, or when eviction must leave a deliberate outlet
  for forensics rather than cut everything (the *ne pas acculer* refinement).
- The mesh is release-only (every guard needs `NET_ADMIN` and a shared namespace); the
  synthetic gate and CI never run it, exactly as for the ARM-7 shield.
