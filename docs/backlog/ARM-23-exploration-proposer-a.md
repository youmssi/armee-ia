### ARM-23 — Exploration proposer (a): parameter search, promoted by the gate

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-22 (competency core), ARM-21 (memory)  ·  **Size:** M

#### Why

The competency core (ARM-22) lets a unit *train* a known method. The vision also wants units that
*discover* — find a tactic that works on the terrain and have it taught onward. ADR-024 makes this
one engine with pluggable proposers feeding one measured gate. This is the first proposer: **(a)
parameter search** — the simplest, fully deterministic, no model.

#### Decision ([ADR-024](../adr/024-exploration-engine.md))

`bench/explore.py` enumerates candidates from a parameter space, scores each on an injected
terrain (`evaluate(candidate, seed)`), keeps the best, then validates that best across seeds
through `catalogue.validate_tactic`. Exploration proposes; measurement disposes. The terrain is
injected, so the engine is pure and tested with no lab and no model. The adversary's field notes
(ADR-022) are the prior: refused candidates are passed as `avoid` and skipped.

#### Behaviour

- `python -m bench explore` drives the **real attacker toolkit** over an in-process synthetic
  terrain: it searches a login password space, discovers the one that logs in, and the multi-seed
  gate promotes it (reproducible → would graduate to the catalogue).
- Explore cheap, validate strict: the search runs on an explore seed; the best candidate is then
  measured across the validate seeds before the gate rules.

#### Acceptance

- The search discovers the working tactic and the gate promotes it; a space with nothing that works
  is refused; the memory prior (`avoid`) skips candidates already known to fail. Pure, unit-tested.
- The demo runs the real `Toolkit.login` code path, not a toy. ruff + full pytest green.

#### Next

- Proposer **(b) plan search** (order and chaining of methods) and **(c) LLM/Ollama**, each another
  candidate source into the same gate.
- Promote for real: run the validate seeds on the **real terrain** and render the survivor as a
  catalogue entry opened in a reviewed PR (ADR-024's graduation).
