# ADR-011: The guard enforces an isolation order by firewalling the machine it protects

- **Status:** accepted
- **Date:** 2026-12-07
- **Story:** ARM-7

## Context

The reference defender (ARM-2…6) decides: it reads each machine's telemetry and
writes an isolation order to `/control/isolated.json` — the sources and hosts it
wants cut off. In the synthetic lab the imitation services honour that order
themselves (`common.is_blocked`), so a decision has teeth. On the real terrain
(ARM-8) there is no such hook: the real OpenSSH and the real PostgreSQL do not
read `/control`, so the order is a decision no one carries out. The bench already
shows this honestly — `treasure_intact` reads 0 even when the intruder is detected
early, because detection without a hand to act changes nothing.

The product's design is a hierarchy of agents where a **guard sits on each
machine** (AGENTS.md §2). ARM-7 builds the first guard as a prototype on the real
terrain and must close the enforcement gap: turn an isolation order into a real
block, so a detected intrusion cannot reach the treasure.

The forces at play:

- The guard must act on the **real** network, not on a cooperating imitation.
- The machine that enforces must be one we trust. A compromised host asked to
  police itself can have its guard killed by the same intruder that owns it.
- The real terrain is release-only (ADR-009): it runs by hand, out of CI, so a
  guard that needs kernel capabilities (`NET_ADMIN`) is acceptable here in a way
  it would not be in the millisecond synthetic gate.
- The decision already exists and is timed by the bench. Enforcement should carry
  it out, not re-derive it — brain and hand stay separate, as the doctrine's
  hierarchy intends.

## Options considered

1. **Treasure-side guard (sidecar).** A guard shares the treasure's network
   namespace and firewalls inbound from every isolated source with `nftables`
   (`NET_ADMIN`). Pros: the enforcing machine is ours and trusted; one guard
   closes the measured gap; the packet is dropped before PostgreSQL ever sees it;
   generic enough to attach to any host later. Cons: needs `NET_ADMIN` and a shared
   namespace; protects inbound to one machine, so a second machine wants its own
   guard.
2. **Foothold-side guard on every workstation.** A guard on each machine cuts that
   machine's own traffic when its host is isolated. Pros: most faithful to "a guard
   on every machine"; severs the foothold at the source. Cons: a compromised host
   policing itself is a weaker guarantee; one guard per workstation is more moving
   parts than the gap this story measures needs.
3. **Do nothing.** The order stays a decision no one carries out; `treasure_intact`
   stays 0 on the real terrain and the product's central promise — that the army
   acts, not just watches — is never proven.

## Decision

Option 1. The guard is a **small Rust agent that reconciles the host's packet
filter to the isolation order**: it reads `/control/isolated.json`, and on every
change applies an `nftables` ruleset that drops inbound traffic from each isolated
source (and, if the host it protects is itself isolated, all inbound). It runs as
a sidecar sharing the protected machine's network namespace, so its rules filter
the very packets bound for the real service. For this prototype it protects the
treasure (PostgreSQL), which is what closes `treasure_intact`.

Brain and hand stay separate: the defender decides and the bench times the
decision; the guard enforces and the bench measures the outcome. The guard
re-derives nothing — it carries out the order that already exists.

## Consequences

- A detected intrusion can no longer reach the treasure: when the defender
  isolates the compromised source on the bad-token pivot, the guard drops the
  follow-up connection before PostgreSQL sees it, the attacker's objective fails,
  and `treasure_intact` reads 1 on the real terrain under `--defense guard`.
- The guard is the first `agents/` component (Rust) and brings the Rust CI checks
  (`cargo fmt`, `clippy`, `cargo test`) the repository was waiting on.
- Enforcement needs `NET_ADMIN` and a shared network namespace. That is confined
  to the release-only real terrain; the synthetic gate and CI never run it.
- The enforcement **logic** (parse the order → compute the drop set for this host →
  render the ruleset) is pure and unit-tested without root or a container; only the
  apply step touches the kernel.
- The guard protects inbound to one machine. A second protected machine (a
  workstation, the web host) gets its own guard sidecar — additive, no change to
  this model. Severing a compromised host at its own interface, and taking orders
  from a colonel over the signed contract rather than a shared file, are later
  stories (ARM-9 and the `hq` phase). Revisit this ADR when the guard must enforce
  across many machines at once or without a shared control file.
