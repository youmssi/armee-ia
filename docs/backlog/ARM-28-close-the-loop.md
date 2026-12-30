### ARM-28 — Close the loop: a unit discovers and trains the competencies it lacks

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-24 (exploration), ARM-26 (training), ARM-27 (escalation)  ·  **Size:** S

#### Why

The pieces were all in place — catalogue, exploration, gate, promotion, training, escalation — but
nothing yet joined them into a self-improving whole. Facing a gap, a unit could only escalate
(ARM-27); it could not *acquire* the missing competency. This closes the loop: a unit discovers,
validates and trains what it lacks until it can mount the assault itself — the "new methods mastered
over time" of the vision.

#### Decision ([ADR-024](../adr/024-exploration-engine.md), [ADR-023](../adr/023-competency-model.md))

`campaign.run_campaign(objective, unit, catalogue)` finds the methods the unit lacks for an
objective, validates the chain through the exploration engine's multi-seed gate, and trains the unit
on the validated chain — then re-checks coverage. Pure: the exploration terrain is the catalogue's
own prerequisite structure.

#### Behaviour

- `python -m bench campaign --objective T1213 --unit soldat`: the soldier starts with gaps on the
  whole pivot/loot/exfil chain; the exploration validates it; the soldier trains on it; and it can
  then mount the assault on T1213 itself — no gap left.
- A unit that already masters the objective has no gap and learns nothing.

#### Acceptance

- `run_campaign` is pure and unit-tested (a unit closes its gap and covers the objective; an already
  competent unit has no gap; every required method is trained). ruff + full pytest green.

#### Next

- Drive the loop from a real gap: a newly added technique the hierarchy does not yet master, then
  discover → validate real → promote → train → cover.
- Proposer (c) LLM/Ollama as the elite's reasoning; surface the loop in the console.
