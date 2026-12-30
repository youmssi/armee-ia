# ADR-024: The exploration engine — one loop, pluggable proposers, measured promotion

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-22 (substrate); proposers in later stories

## Context

The competency model ([ADR-023](023-competency-model.md)) lets a unit *train* a known method and
raise its proficiency — deterministic, no intelligence. The vision also wants units that **master
autonomously and invent**: discover a tactic that is not yet in the catalogue, on a training ground
("the playground the trainee may modify to explore"), and have it taught down the hierarchy. That
is a second loop — **discovery** — and the question is how it works without becoming a black box we
cannot trust.

## Options considered

1. **One engine, a portfolio of proposers, one measured validation gate (chosen).** Discovery is a
   single loop — *propose a candidate tactic → evaluate it on the terrain → pass the validation
   gate → promote*. What differs is only *who proposes*: (a) parameter search, (b) plan/sequence
   search, (c) a reasoning model (LLM/Ollama). All three feed the same queue and the same gate, so
   they run **together**, and (c) is pluggable — a+b run with no model at all.
2. **A separate engine per proposer.** Three pipelines, three validation paths, drift between them;
   and it hides that they are the same search with different priors.
3. **Trust the model's invention directly (no gate).** A black box; nothing in the project works
   this way. Exploration must *propose*, measurement must *dispose*.

## Decision

- **One loop, three proposers.** (a) mutate a known method's **parameters**; (b) mutate the
  **plan** (order and chaining of methods); (c) an **LLM** (local Ollama, [ADR-008]) reasons about
  the terrain and proposes a candidate. All propose into one queue; (c) is optional and enfichable.
  The adversary's **field notes** (ADR-022) are the proposers' prior: what was refused prunes the
  search, what worked seeds it.
- **The validation gate is measurement.** A candidate is retained only if it is **reproducible
  across seeds**: at least `min_seeds` runs, mean score at or above a threshold. Exploration
  proposes, the gate disposes — no tactic is trusted, it is measured.
- **Terrain policy: explore cheap, validate real.** Proposers search on the **synthetic** terrain
  (thousands of trials, free); a candidate is only *promoted* after passing the gate on the **real**
  terrain. Nothing enters the catalogue without working for real; the inner loop stays tractable.
  The terrain for each phase is a parameter — it can be turned all the way to real when wanted.
- **Promotion = a reviewed graduation from memory into doctrine.** A discovered-and-validated tactic
  lives first in the memory layer (JSONL/SQLite); graduating it means rendering it as a catalogue
  entry and opening a **reviewed pull request**. Discovery in memory → doctrine by review → trainable
  by every unit below. This is exactly the project's own workflow.
- **Bounded and lab-only.** Exploration varies only *within* the sandbox the toolkit already guards
  (lab-only hosts, bounded steps and time). "Modifying the playground" never means escaping it.

## Consequences

- "Use a, b and c at once" is real: they are proposers in one engine, not rival engines, and the
  deterministic ones (a, b) ship first with no model dependency; the LLM proposer plugs in when a
  local model is stood up.
- Autonomous mastery needs no LLM (training is measurement); autonomous *invention* spans a
  spectrum from cheap search to LLM reasoning — and only what survives the real, multi-seed gate is
  ever taught.
- The substrate (catalogue, sheet, **validation gate**) is ARM-22; the proposers and the
  real-terrain promotion are the stories that follow.
