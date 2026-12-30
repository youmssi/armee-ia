### ARM-26 — Train from the playbook: a unit's competency grows toward the mastered level

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-22 (competency sheets), ARM-25 (playbook)  ·  **Size:** S

#### Why

ARM-25 graduates validated tactics into the playbook, but the competency sheets (ARM-22) stayed
inert — no unit actually *gained* anything from a graduation. This is the transmission the hierarchy
is built on, and the heart of the "bac à compétence": once a tactic is in the playbook, any unit
that needs it comes and trains, and its competency grows toward the mastered level.

#### Decision ([ADR-023](../adr/023-competency-model.md))

`competency.train_on_playbook(sheet, playbook, terrain=...)` moves a unit's proficiency on each
graduated tactic toward the level it reached on its training ground — reusing `CompetencySheet.train`,
so repeated training converges. Pure. `python -m bench train --unit <name>` loads the playbook,
trains the unit, saves its sheet, and shows what it now masters.

#### Behaviour

- A recruit masters nothing; after training on the playbook (which holds the real-validated T1110),
  it masters T1110 at proficiency 1.0.
- Training can be scoped to a terrain (train only on what was validated for real).

#### Acceptance

- `train_on_playbook` is pure and unit-tested (a fresh unit gains the graduated proficiency; terrain
  scoping works). `bench train` shows the before/after mastery. ruff + full pytest green.

#### Next

- Surface the playbook and the competency sheets in the console (who masters what).
- Escalation: a unit attempts with the methods it masters and calls a higher/elite unit for the
  rest; proposer (c) LLM/Ollama as the elite's reasoning.
