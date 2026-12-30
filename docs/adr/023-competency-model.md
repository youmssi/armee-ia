# ADR-023: The competency model — a catalogue of methods and a proficiency sheet per unit

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-22

## Context

The army, like a real one, should carry **known competencies**: each unit masters certain combat
methods (techniques) and tools, a soldier a standard baseline, higher ranks more, an elite unit
nearly all. A method must be *trainable* — a unit that needs it comes to a training ground and
masters it — and *transmissible* — a method, once known, can be taught down the hierarchy. Today
none of this is first-class: techniques exist only as MITRE ids tagged on scenarios, tools only as
the attacker's `toolkit`, and nothing records who masters what, or how well.

This is the agnostic **core** the whole capability system stands on. It must be real (grounded in
what already runs), honest (mastery is measured, not asserted), and force-neutral (the same
machinery serves attacker and defender).

## Options considered

1. **A catalogue of methods + a proficiency sheet per unit, mastery measured on a training ground
   (chosen).** The catalogue is declarative doctrine (git-committed, reviewed), each method keyed
   by its **MITRE ATT&CK** id and enriched with our own fields (layer, observable signature, tools,
   prerequisites, training ground). A unit's **competency sheet** maps method → proficiency in
   `[0, 1]`, and that number *is* the unit's measured success rate on the method's training ground —
   so mastery is an empirical fact, like every other number in the project, not a hand-set level.
2. **MITRE ids alone.** A taxonomy of names, no layer, no observable, no tools, no training ground,
   no proficiency — not enough to train, measure or transmit.
3. **A bespoke home-grown catalogue.** Loses the real, standard anchor we are already half-using
   and that grounds the design empirically.
4. **Binary mastery (masters / does not).** Cannot express "average on this technique", and does
   not fit the robustness-weighted `0..1` scoring the project is heading toward.

## Decision

- **Catalogue** (`bench/catalogue.yaml`, doctrine): each method = a **MITRE id** + our fields —
  `layer` (network / app / db / host), `tactic`, `tools` (ids of toolkit actions), `observable`
  (what it emits in our telemetry), `requires` (prerequisite methods), `training_ground` (a
  scenario id). A small **tools** catalogue mirrors the attacker toolkit; a test keeps the two from
  drifting. Seeded from what already runs: T1046, T1110, T1078, T1552.001, T1090.001, T1213.
- **Competency sheet** (`bench/competency.py`): per unit, `method_id → proficiency ∈ [0,1]`.
  `train(method, score)` moves the proficiency toward the latest measured score (an exponential
  mean, so repeated training converges); `masters(method, threshold)` reads it. A unit starts
  knowing nothing and earns every number on a training ground.
- **Graded, measured.** Proficiency is the measured score on the training ground — `0..1`,
  continuous, grounded.
- **Storage** follows ADR-021/022: the catalogue is doctrine (git, reviewed); the sheets are
  memory (JSONL now, SQLite when scale asks).

## Consequences

- The army can now say, of any unit, exactly which methods it masters and how well — the "trace
  mémoire" of its training, grounded in measurement.
- The core is force-neutral: the same catalogue + sheet describe an attacker's offensive methods or
  a defender's counters (our tiers reference/guard/vanguard/sentinel/tarpit are already competencies
  waiting to be declared).
- It is the substrate the exploration engine ([ADR-024](024-exploration-engine.md)) plugs into:
  discovery proposes new methods, the training ground measures them, and validated ones are
  catalogued and become trainable down the hierarchy.
