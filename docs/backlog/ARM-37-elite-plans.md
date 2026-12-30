### ARM-37 — The elite plans the chain (proposer c over the catalogue)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-34 (proposer c), ARM-24 (plan gate)  ·  **Size:** S

#### Why

Proposer (c) reasoned its way to a password (ARM-34). The reasoning tier should also discover the
*chain* — the ordering of methods that reaches an objective respecting prerequisites — the problem
proposer (b) solves by brute-force search. Here the elite reasons it out, and the same plan gate
decides.

#### What

- `proposer_llm.build_prompt(..., ordered=True)` / `LLMProposer.propose(goal, ordered=True)` ask the
  model for a JSON array in execution order rather than ranked candidates.
- `bench elite --plan` gives the model the methods needed for `T1213` and their prerequisites, asks
  for a valid ordering, keeps the known method ids in the model's order, and validates it with
  `plan_reaches` — the same check proposer (b) searches against.

#### Behaviour

- `bench elite --plan --fake` (offline): a canned valid chain `T1552.001 → T1090.001 → T1213` is
  promoted; a bad ordering would be refused.
- `bench elite --plan --model qwen2.5:0.5b` (real local model): given the prerequisites, the 0.5B
  model orders the chain `T1090.001 → T1552.001 → T1213` (both prerequisites before the objective)
  → the plan gate promotes it.

#### Acceptance

- Unit tests cover the ordered prompt and the ordered proposal path (no network). `bench elite
  --plan --fake` promotes; the password mode is unchanged. ruff + full pytest green (173). Real local
  model run captured.

#### Next

- Feed the elite a closed gap (ARM-28) as its objective; surface the elite's reasoning in the console.
