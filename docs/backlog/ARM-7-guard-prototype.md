### ARM-7 — Guard prototype: enforce the isolation order on the real terrain

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-8 (merged)  ·  **Size:** L

#### Why

The reference defender already decides who to cut off, and on the real terrain
(ARM-8) the bench times that decision — but nothing carries it out, so the real
PostgreSQL still serves the intruder and `treasure_intact` reads 0 even when the
intrusion is detected early. The product's promise is an army that *acts*, not one
that only watches. This story builds the first guard: the hand that turns an
isolation order into a real block on the real terrain, and so closes the gap
ARM-8 left open.

#### Decision

The guard is a small Rust agent that reconciles the protected machine's packet
filter to the defender's isolation order ([ADR-011](../adr/011-guard-enforcement-model.md)):
it reads `/control/isolated.json` and applies an `nftables` ruleset dropping
inbound from every isolated source. It runs as a sidecar sharing the treasure's
network namespace, so a dropped packet never reaches PostgreSQL. Brain and hand
stay separate — the defender decides and the bench times it; the guard enforces
and the bench measures the outcome. It is the first `agents/` component and brings
the Rust CI checks. It is release-only on the real terrain, never run in CI.

#### Behaviour

| Where | Before | After |
|---|---|---|
| real terrain | the defender decides; nothing blocks; the real PostgreSQL serves the intruder | a guard sidecar drops the isolated source before PostgreSQL sees it |
| `--defense` | `none` or `reference` | + `guard`: the defender decides and the guard enforces |
| `treasure_intact` (real) | 0 even when detected early | 1 under `--defense guard` — the pivot is blocked, the objective fails |
| CI | Python and proto checks | + a Rust job (`cargo fmt`, `clippy`, `cargo test`) |

#### Acceptance criteria

- [ ] A Rust `guard` agent reconciles `nftables` to `/control/isolated.json`:
      inbound from each isolated source is dropped, and if the host it protects is
      itself isolated, all inbound is dropped. The reconcile is idempotent and
      applied atomically on every change.
- [ ] The enforcement logic — parse the order, compute the drop set for this host,
      render the ruleset — is pure and unit-tested with `cargo test`, needing no
      root and no container.
- [ ] On the real terrain under `--defense guard`, the bad-token pivot is detected,
      the guard drops the compromised source, the follow-up connection to the real
      PostgreSQL is refused, the attacker's objective fails, and `treasure_intact`
      reads 1 — against the same scenario that reads 0 under `--defense reference`.
- [ ] The guard reads only `/control` (the order). It never reads `/world` or
      `/groundtruth`, and makes no detection decision of its own.
- [ ] Configuration (the control file, the poll interval, the protected host and
      its addresses) comes from the environment, documented in `.env.example`;
      a missing required value fails fast.
- [ ] The guard runs only on the real terrain and only under `--defense guard`;
      the synthetic gate, the CI smoke run and the other real tracks are unchanged.
- [ ] CI gains a Rust job running `cargo fmt --check`, `cargo clippy -D warnings`
      and `cargo test` for `agents/`.
- [ ] `rustfmt`/`clippy` clean, `ruff` clean, the Python suite passes, and a real
      `--defense guard` baseline is recorded showing `treasure_intact = 1`.

#### Out of scope

- **Local detection.** This guard enforces an order it is given; it does not decide
  whom to isolate. A guard that reads its own machine's telemetry and detects is a
  later step.
- **Orders over the signed contract.** The guard reads a shared control file, not a
  Protobuf order from a colonel over NATS. Wiring the guard to `hq` is the `hq`
  phase (ADR-002, ADR-004).
- **A guard on every machine.** Only the treasure is protected here; a workstation
  or the web host each get their own sidecar later — additive, same model.
- **Severing a compromised host at its own interface** (foothold-side enforcement)
  and **assumed-breach eviction** → ARM-9.
- **Windows or cloud-VM hosts** → a later terrain profile.
