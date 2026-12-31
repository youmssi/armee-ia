### ARM-86 — the capability registry: every technique as hand + posture + ground + measure (Arc C, step 1)

**Type:** refactor  ·  **Repos:** armee-ia  ·
**Dependencies:** ADR-023 (competency model), ADR-028 (Arc C), ARM-76 (the arc) — merged  ·
**Size:** S

#### Why

Arc C (ARM-76) asks that a mastered technique become a pluggable, checked operation. The motif
already existed in two catalogues, but nothing checked the whole: a defence method named no agent,
and four named a training ground that cannot produce their measure, so replaying that ground
trained nothing.

#### Decision

A registry over the two catalogues, not a new engine (ARM-76, "scope"). The catalogues stay the
source of truth; `bench/capabilities.py` reads both into one shape and checks it.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `python -m bench capabilities` | — | lists the 15 capabilities; exits 1 on any problem |
| `defense_catalogue.yaml` | no agent; four unusable grounds | an `agent` per method; grounds that produce the measure |
| `DefenseCatalogue.check_integrity` | synthetic grounds only | synthetic and real grounds |

Grounds corrected: Containment `R3-pivot` → `RRC-caldera-pivot`; Exhaustion `R1-scan` →
`RR5-tarpit`; Beacon sensing `R3-pivot` → `RR6-spy`; Locking the gate `R2-password-guessing` →
`RR2-password-guessing`. Grading is unchanged: a posture is still graded wherever its measure is
eligible (ARM-32, ARM-68); the training ground is where a unit replays to train it.

#### Acceptance criteria

- [x] Every attack and defence method appears once, with its side.
- [x] The registry is sound today.
- [x] Every defence capability names an agent whose code exists.
- [x] A ground that cannot produce the measure, an unknown agent and an unknown tool are refused.

#### Checks

- `ruff check`, `ruff format --check`, `pytest` (267); `python -m bench capabilities` sound;
  console snapshot regenerated, unchanged.

#### Open question

- Containment (`foothold_contained`) is only eligible on the Caldera ground today, which is
  release-only. If the real pivot (`RR3-pivot`) should measure it too, its scenario must say so.

#### Out of scope

- The new unit measures of Arc C (reactivity, autonomy under intermittent signal, information
  capacity): one story each, proven on the real terrain.
