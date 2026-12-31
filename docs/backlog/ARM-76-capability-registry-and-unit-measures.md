### ARM-76 — a capability registry, and new unit measures

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ADR-023 (competency model), ADR-028  ·  **Size:** L (incremental)  ·
**Theme:** mastering a technique becomes a pluggable operation, with richer unit measures

#### Why

The owner wants a mastered technique (a method of hacking, communication, or performance) to be
**introduced into the code as a reusable capability** a unit can train on and use — and to measure
qualities the current postures do not: reactivity, autonomy under weak signal, information capacity.

#### What (arc — each a small story)

- **capability registry** ([ARM-86](ARM-86-capability-registry.md), done) — formalise the motif the catalogue already is: a capability =
  (script/agent) + (posture) + (training ground) + (real measure). Adding one becomes a cadred
  operation; a unit can replay the ground to "train".
- **reactivity** — latency from order to action, the attacker-side analogue of `isolation_time_s`
  (a `decay` grade on a new measure). *Done first on the defence side, by the owner's choice: from
  the général's order to the guards' packet filter ([ARM-87](ARM-87-order-reactivity.md)).*
- **autonomy under intermittent signal** ([ARM-91](ARM-91-implant-autonomy.md), done) — can a unit
  keep acting/exploring when the C2 link drops, without being caught. *Done on the attack side, by
  the owner's choice: the général cuts the foothold off (ARM-87) and releases it (ARM-88), and the
  on-host implant keeps its local recon through the blackout.*
- **information capacity** ([ARM-92](ARM-92-information-capacity.md), done) — how much a unit
  stores and carries, measured on the implant: the haul it gathers while cut off and carries out
  when the link returns (store-and-forward, shared with Arc D).

#### Acceptance

- Red-first per measure: a real capture that moves the measure; each measure graded by the existing
  grade types or a justified new one.
- Grounded: measures recomputed from committed real events where possible; visual proof.
- Gates green; one story per measure so the arc stays incremental.

#### Scope / not yet

- The registry is a refactor of the existing catalogue motif, not a new engine. Fusion of the stored
  information is Arc D (ARM-77).
