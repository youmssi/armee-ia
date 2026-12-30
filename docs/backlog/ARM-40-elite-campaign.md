### ARM-40 — The elite drives the gap-closing campaign

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-28 (campaign), ARM-37 (elite plans)  ·  **Size:** S

#### Why

The self-improving campaign (ARM-28) closed a unit's gap by *searching* the catalogue for a valid
chain (proposer b). ARM-37 gave the elite the ability to *reason* a chain out (proposer c). This
joins them: the elite can drive the campaign — propose the chain, the same gate decides, the unit
trains on it.

#### What

- `run_campaign(..., plan=…)` accepts a chain the elite reasoned out and validates it through the
  same multi-seed gate (`plan_reaches`) instead of searching; the result reports the chain and its
  source (`search` or `elite`). A chain that does not reach the objective is refused and nothing is
  trained.
- `bench campaign --elite` sources the chain from the LLM proposer (`--fake` offline, `--model` a
  local model); the campaign trains the unit only if the gate promotes the proposed chain.

#### Behaviour

- `bench campaign --unit soldat --elite --fake` (offline): the canned valid chain is validated and
  the soldier closes its gap on `T1213`.
- `bench campaign --unit soldat --elite --model qwen2.5:0.5b` (real local model): the model reasons
  the chain `T1090.001 → T1552.001 → T1213`, the gate promotes it, and the soldier trains up to cover
  the objective itself.

#### Acceptance

- Unit tests cover a valid elite plan (closes the gap, source `elite`) and an invalid one (refused,
  trains nothing); the search-driven path is unchanged. ruff + full pytest green (175). Real local
  model run captured.

#### Next

- Surface a campaign on the console; a smoother attacker-path animation.
