### ARM-25 — Promotion: graduate a tactic validated on the real terrain into the playbook

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-22 (catalogue + gate), ARM-23/24 (proposers)  ·  **Size:** M

#### Why

Exploration (ARM-23/24) discovers tactics on the cheap synthetic terrain. ADR-024's rule is
*explore synthetic, validate real*: nothing is taught until it works for real. This closes the
loop — a surviving tactic is validated on the **real** services across seeds and, if it holds,
graduated into the **playbook**: the durable, transmissible record of a mastered tactic (the "bac à
compétence"), ready for any unit to train on.

#### Decision ([ADR-024](../adr/024-exploration-engine.md))

`bench/promote.py` is pure: `playbook_entry` puts a method's real-terrain scores to the multi-seed
gate and renders an entry carrying its catalogue identity, the terrain, the seeds and the measured
proficiency; `write_playbook` records it once per (method, terrain). The graduation itself is a
reviewed pull request — the module renders the entry, a person merges it. `python -m bench promote`
runs the real terrain across seeds, scores each by whether the attacker reached its objective, and
writes the entry only when the gate promotes it.

#### Behaviour

- `python -m bench promote --method T1110 --scenario RR2-password-guessing --reps 3` brings up the
  real terrain, runs the brute force across seeds, measures its proficiency, and — if it survives
  the gate — writes `bench/playbooks.yaml`, the first graduated competency.
- Explore cheap, validate real: only the single survivor is run on the real terrain, not a search.

#### Acceptance

- The pure machinery is unit-tested (reproducible scores promote; a failing method does not; the
  playbook keeps one entry per method and terrain). The real run graduates a method measured on
  real OpenSSH. ruff + full pytest green.

#### Next

- Feed a promoted playbook entry back into the competency sheets (a unit that trains on it gains
  proficiency), and surface the playbook in the console.
- Proposer (c) LLM/Ollama as a third candidate source into the same loop.
