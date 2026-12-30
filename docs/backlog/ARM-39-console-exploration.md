### ARM-39 — Surface the exploration engine in the console

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-29/35 (console competency), ARM-34/37 (proposers)  ·  **Size:** S

#### Why

The console showed *what* the army can do and *that* methods graduate, but not *how* a tactic is
discovered and promoted. The exploration engine (ADR-024) is one loop with three pluggable
proposers; surfacing them closes the story — the attacker catalogue, the discovery, the graduation.

#### What

- `bench console-data` computes an `exploration` block: proposer (a) parameter search and proposer
  (b) plan search are deterministic, so their real discovered-and-promoted results are computed into
  the snapshot (a → `password=hunter2`, b → the chain `T1090.001 → T1552.001 → T1213`). Proposer (c)
  is the reasoning tier, run live against a local model via `bench elite`, so it is surfaced as the
  mechanism (`promoted: null`, "enfichable"), never a fabricated result.
- The console renders a "Comment l'armée découvre" panel: a card per proposer with its goal, its
  discovery and the gate verdict (promu / enfichable).

#### Honesty

Only deterministic, reproducible results are baked into the committed snapshot; the LLM tier is shown
as a mechanism to run, not a recorded outcome — so the drift guard stays meaningful and the panel
never claims a model result it did not compute.

#### Acceptance

- Python: the snapshot carries the three proposers; (a)/(b) promoted, (c) `null`; drift guard holds.
- Console: zod schema (`exploration` defaults `[]` for old snapshots) + a component test. Python 173
  and console (26) gates green; `next build` green.

#### Next

- A smoother attacker-path animation; the elite proposing from the console.
