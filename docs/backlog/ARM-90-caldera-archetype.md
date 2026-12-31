### ARM-90 — a Caldera intruder is classed by its attack plan (Arc A follow-up)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-79 (archetype), ARM-89 (archetype in the fleet), ARM-8b (Caldera) — merged  ·
**Size:** S

#### Why

ARM-79 left the release-only Caldera runs unclassified. Under defence the Caldera agent is evicted
before its pivot ability runs, so its footprint alone holds a foothold, a recon and a loot, and no
move. Read by footprint only, it would be no implant at all, or a scout once its call home is
recorded, although its adversary profile set out to pivot to the treasure.

#### Decision

The owner's rule (2026-12-31): class such an intruder **by its plan**. The pinned adversary profile
(`lab/real/caldera/stockpile/adversaries/armee-real-pivot.yml`) lists its abilities in order; their
ATT&CK tactics, mapped with the reduction's own `TACTIC_PHASE`, give its planned phases. A Caldera
episode records them as `intent`, and the archetype reads what the attack attempted **and** what it
planned. Our own attacker scripts record every step they try, so they carry no `intent`.

The two committed Caldera captures (`real-sentinel-RRC-caldera-pivot`, `real-vanguard-RRC-caldera-
pivot`) gained their `intent`, derived from the same pinned profile that drove them; nothing else
in them changed.

#### Acceptance criteria

- [x] An intruder stopped before its planned pivot is a soldier; a plan without a move adds nothing.
- [x] The pinned adversary plans a pivot; an unknown adversary has no plan.
- [x] A Caldera episode carries its plan; other episodes do not.
- [x] The committed Caldera captures read as soldiers, in the bench, in hq's fleet (via `emit`)
  and in the console's runs table.

#### Checks and proof

- `ruff check`, `ruff format --check`, `pytest` (286); console lint, vitest (56), build.
- End to end: the two Caldera captures and one RR6 capture emitted to a real hq gave
  `byArchetype` soldat 2, éclaireur 1.
- Scoring is unchanged: `intent` is read only by the archetype, never by the metrics.
