### ARM-29 — Surface the competency system in the console

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-22..28 (the competency system)  ·  **Size:** M

#### Why

The whole competency system lived only on the command line. The console already renders the terrain
and the captured runs from a single source the bench writes; the competency state deserves the same
treatment, so the catalogue, the graduated playbook, the roster and an assault are visible at a
glance — "on teste de façon vision".

#### Decision

The bench writes a competency snapshot (`bench console-data` → `bench/competency.snapshot.json`): the
catalogue, the playbook, the roster by rank, and a sample assault with its escalations, all computed
from the doctrine files. The console reads and zod-validates it (`loadCompetency`) and renders it
(`Competency`). A Python test guards the committed snapshot against drift — the same discipline as
the lab's `topology.json`.

#### Behaviour

- The home page gains a competency panel: the catalogue (each method with its tactic, layer, and
  whether it is graduated — proven on a terrain), the ranks and what each masters (graduated
  methods highlighted), and the assault on T1213 showing which rank covers each step and what
  escalates to the elite, with the COUVERT verdict.

#### Acceptance

- `build_snapshot` / `render_snapshot` are tested, and the committed snapshot matches (drift guard).
  The `Competency` component is unit-tested (catalogue rows, graduated badge, ranks, escalation,
  empty state). Python ruff + pytest green; console typecheck + lint + vitest green; `next build`
  clean; screenshot captured.

#### Next

- Make the panel live/interactive (filter by layer, open a method's training ground).
- Proposer (c) LLM/Ollama as the elite's reasoning.
