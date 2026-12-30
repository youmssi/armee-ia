### ARM-21 — The adversary remembers: field notes carried between episodes

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-8 (AI adversary)  ·  **Size:** M

#### Why

The vision's adversary grows simple → complex by **reuse**: it carries steps, errors and code
from earlier attempts forward, so the attack sharpens and the defence has to keep up. Today the
reasoning adversary starts every episode cold and rediscovers the terrain each run. This is the
first brick: the adversary keeps a memory.

#### Decision ([ADR-022](../adr/022-adversary-memory.md))

After an episode, a pure function distils the transcript the loop already keeps into *what worked*
and *what was refused* (`memory.field_notes`). The next episode is handed those notes as a short
briefing, so it reuses what worked and skips the dead ends. The loop returns the notes it produced,
to feed the next. Pure and transport-free: unit-tested with a scripted model, no container, no LLM.

#### Behaviour

- `run_episode(..., prior_notes=...)` prepends a briefing ("reuse what worked; do not repeat what
  was refused") and returns `Episode.notes` — this run's `{worked, refused}`.
- Briefed with an earlier run's notes, the adversary skips the dead end it already found and
  reaches the treasure in fewer steps.

#### Acceptance

- A failing test first: there is no `memory`, and `run_episode` has no `prior_notes`.
- `field_notes` / `render_briefing` are pure and unit-tested (worked vs refused from the toolkit's
  own result vocabulary — wrong credentials, closed port, missing file; de-duplicated; empty
  yields no briefing). The reuse is proven: a briefed run wins in fewer steps and never touches
  the dead end again. ruff + full pytest green.

#### Next

- Persist notes between bench runs so a release campaign compounds across reps.
- Surface the briefing in the episode so the console shows *what the attacker remembered*.
- Carry discovered facts (credentials, reachable hosts), not only move outcomes — toward the
  strategy tree (recruit → veteran → AI).
