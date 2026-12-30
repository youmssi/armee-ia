### ARM-50 — the adversary chains strategies, escalating on failure

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-2 (bench), ARM-3/4 (attacker levels)  ·  **Size:** M  ·
**Theme:** [vision §3](../vision/README.md) — l'adversaire, un arbre de stratégies

#### Why

The vision builds the adversary progressively: start with the simplest, commonest cases
(a guessed password, a weak account), climb in difficulty, and **reuse** what came before —
"si telle approche échoue (tel message), on passe à la suivante." Until now each scenario
was a single fixed script; nothing composed them into an attempt that reacts to failure and
escalates.

#### What

- `lab/attacker/chain.py` ([ADR-027](../adr/027-adversary-strategy-chain.md)): a pure engine.
  A `Strategy(name, technique, attempt)` returns truthy on success / falsy on failure;
  `run_chain(strategies, context)` tries them in order, stops at the first success, and
  returns `(winner, result, trace)`. It records nothing itself — each strategy's own script
  logs the ground truth, so the escalation is legible from the timeline.
- `lab/attacker/adaptive.py` (scenario R3b): the first chain — **guess a weak password
  (T1110.001)**, and on failure **escalate to a leaked valid account (T1078)**; either
  foothold reuses the pivot's `loot_and_bounce` to reach the treasure. It reuses R2's
  `guess` and R3's tail rather than reimplementing them.

#### Behaviour

- When no weak password works, the chain falls back to the leaked account and still reaches
  the treasure; when a weak password works, guessing wins and the leak is never used.

#### Acceptance

- `run_chain` unit tests (stops at first success; reports total failure). An end-to-end test
  runs the **real** scripts against an in-process auth server (real sockets): guessing is
  tried and rejected across the wordlists, then the T1078 login wins and the ground truth
  shows `initial_access` T1110.001 `ok=false` -> T1078 `ok=true` -> `objective` `ok=true`.
  `pytest`, `ruff` clean.
- Real proof: the recorded ground-truth timeline of a live chain run (captured in the PR).

#### Scope / not yet

- A single ordered chain with a generic failure signal. Branching on the *specific* failure
  message, and more strategies (weak accounts, reused error-driven handoffs), extend it.
- The scenario's **console capture** on the terrain is the next brick (needs a lab run).

#### Next

- Wire R3b into the bench scenarios and capture it as an episode, so the console replays one
  approach giving way to the next on the map.
