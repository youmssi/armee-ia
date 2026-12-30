### ARM-31 — Surface the defender catalogue in the console

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-29 (console competency), ARM-30 (defender core)  ·  **Size:** S

#### Why

ARM-29 surfaced the attacker side of the competency system; ARM-30 built the defender's mirror. The
console should show both, so the army's offence and defence read side by side.

#### Decision

The competency snapshot (`bench console-data`) gains a `defense` block: the defensive postures with
their layer, the real measure that grades each, and their doctrine. The console's `Competency`
component renders a "Postures défensives" panel below the assault. The snapshot schema defaults
`defense` to empty, so a snapshot written before this story still validates.

Per-tier grading from captured episodes is deliberately *not* shown yet: measures like
`treasure_intact` read 1.0 even with no defence when the attack never reached that stage, so grading
a tier from raw episodes would over-credit the no-defence runs. That waits until measure-eligibility
per scenario is wired.

#### Behaviour

- The home page shows the six defensive postures (containment, early isolation, treasure protection,
  detection, deception, exhaustion), each with its layer, grading measure and doctrine.

#### Acceptance

- Snapshot carries `defense`; the drift guard still holds. The `Competency` component renders the
  postures (unit-tested). Python ruff + pytest green; console typecheck + lint + vitest green;
  `next build` clean; screenshot captured.

#### Next

- Grade each defence tier from eligible measures and show its demonstrated proficiency.
- Proposer (c) LLM/Ollama as the elite's reasoning.
