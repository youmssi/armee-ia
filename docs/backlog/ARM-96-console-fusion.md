### ARM-96 — hq's fused picture on the console (Arc D, step 4)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-93 (confidence tagging), ARM-94 (correlation), ARM-95 (the payoff), ARM-29 (the snapshot)  ·
**Size:** S  ·  **Theme:** make the fusion visible — the firm picture against the partial

#### Why

Arc D's fusion was built as bench commands (`bench fusion`, `correlate`, `fuse`); the owner chose to
surface it on the console, the user-facing step. hq now holds a picture pieced from two independent
observations, and the console should show what it holds firm against what it only reconstituted.

#### What

- **bench/console_data.py** — the competency snapshot gains a `fusion` section, computed from the
  two committed real captures (the implant journal and the two-patrol flow capture): the
  reconstituted fragments (ARM-93), the correlated flows (ARM-94), and the fused result (ARM-95).
  The snapshot stays the generated artifact, guarded by the drift test, as the rest is.
- **console** — `FusionPicture` renders the three readings: fragments confirmed against partial,
  the flows confirmed from both ends, and how a confirmed flow raised this host's partial fragments
  to a firm picture. Wired into the page above the competency view. Zod schema and a vitest test.

#### Behaviour (from the committed snapshot, host ws2)

Fragments: 4 confirmed, 4 partial (84 records reconstituted, 50 % of the picture). Flows: 1 confirmed
from both ends. After correlation: the 4 partial fragments are raised — image ferme.

#### Acceptance

- [x] The snapshot carries the fusion section, regenerated and guarded by the drift test.
- [x] `FusionPicture` shows the reconstituted fragments, the correlated flow, and the raised
  fragments, with an empty state (`FusionPicture.test.tsx`).
- [x] `ruff` + `pytest`; console `eslint` + `vitest` (60) + `build` clean.

#### Scope / not yet

- A live hq surface (not only the captured snapshot) for the fused picture — a follow-up.
- A per-window match, a single combined capture, the tethered contrast — the remaining Arc C/D
  polish.
