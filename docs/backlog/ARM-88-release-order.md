### ARM-88 — the général lifts an isolation it gave (Arc B, follow-up of ARM-85)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-85 (orders reach the guards), ARM-87 (reactivity), ADR-031 — merged  ·
**Size:** S

#### Why

Since ARM-85 the général's isolations reach the guards, but they could only grow: once a host was
cut off, nothing but editing a file let it back. ADR-031 named lifting an isolation as the next
step.

#### Decision

Two release orders in `orders.yaml`, `release-host` and `release-zone`, with `effect: release`.
Letting a host back in is consequential, so both are manoeuvres: they wait for the général's yes.
A release takes its target out of the général's own file (`command.json`); the defender's
isolations stay in force, so the général never overrides a reflex. The prompt says which hosts the
release frees, and the guards report it like any order, so its reactivity is measured too.

#### Acceptance criteria

- [x] Both release orders are manoeuvres with a host or zone target.
- [x] Releasing a host takes the host and its addresses out; releasing a zone lifts every host in
  it; other isolations stay.
- [x] The prompt says "→ libère …"; a rejected release changes nothing.

#### Checks and proof

- `ruff check`, `ruff format --check`, `pytest` (279); `python -m bench capabilities` sound.
- Real guard with real nftables in its own network namespace, the général against a real hq:
  `contain-foothold:ws2` on autopilot → db drops `ip saddr { 10.66.2.22, 10.66.3.22 }` (in force in
  0.02 s); then `release-host:ws2` approved → db's input chain is empty again (in force in 0.22 s).
- Not run: the full docker real terrain.

#### Out of scope

- Lifting an isolation the defender decided: the defender's rules own their file.
