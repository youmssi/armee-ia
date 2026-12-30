### ARM-22 — The competency core: a catalogue of methods and a proficiency sheet per unit

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-8 (toolkit/MITRE tags), ARM-21 (memory)  ·  **Size:** M

#### Why

The army should carry **known competencies**, like a real one: each unit masters certain combat
methods and tools — a soldier a standard baseline, higher ranks more, an elite unit nearly all —
and a method must be *trainable* (a unit masters it on a training ground) and *transmissible*
(taught down the hierarchy). Today techniques exist only as MITRE ids tagged on scenarios and tools
only as the attacker's `toolkit`; nothing records who masters what, or how well. This is the
agnostic **core** the whole capability system — and the exploration engine — stands on.

#### Decision ([ADR-023](../adr/023-competency-model.md), [ADR-024](../adr/024-exploration-engine.md))

- A **catalogue** of methods (`bench/catalogue.yaml`), each keyed by its **MITRE ATT&CK** id and
  enriched with our fields: layer (network/app/db/host), tactic, tools, observable signature,
  prerequisites, training ground (a scenario). Seeded from what already runs.
- A **competency sheet** per unit (`bench/competency.py`): `method_id → proficiency ∈ [0,1]`, where
  the number *is* the unit's measured success on the method's training ground. `train` moves it
  toward the latest measured score (an exponential mean); a unit earns every number.
- The **exploration gate** (`validate_tactic`): a discovered tactic is retained only when
  reproducible across seeds — exploration proposes, measurement disposes.

#### Behaviour

- `python -m bench catalogue` renders the methods by tactic and checks the catalogue is sound
  (tools match the toolkit, training grounds are real scenarios, the prerequisite graph is acyclic).
- Mastery is graded and measured: a fresh unit masters nothing; training raises proficiency toward
  the measured score; a method that keeps failing stays unmastered.

#### Acceptance

- Catalogue integrity is proven against the **real** scenarios and the **real** toolkit (no drift).
- The competency sheet is pure and unit-tested (fresh unit masters nothing; training converges;
  weak method stays unmastered; JSONL round-trip). The gate passes only on reproducible,
  above-threshold, multi-seed scores. ruff + full pytest green.

#### Next

- The **proposers** a (parameters) and b (plan) on the core, then c (LLM/Ollama), each feeding the
  one gate (ADR-024); explore synthetic, validate real.
- Seed competency sheets from the measured scores of real episodes already captured (ARM-20).
- The same core applied to the **defender** (the tiers reference/guard/vanguard/sentinel/tarpit as
  declared competencies).
