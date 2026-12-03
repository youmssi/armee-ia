### ARM-2 — Isolated lab, test bench and the first measured principles

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-1 (merged)  ·  **Size:** L

#### Why

The doctrine promises that a version is never shipped when a principle's score
drops. That promise needs a terrain where attacks are replayed identically, a
ground truth of what the attacker did, and a scoreboard. Without it, no agent can
be judged.

#### Decision

- The lab runs on Docker or Podman compose, on internal-only networks
  (`10.66.0.0/16`), with stdlib-only Python services.
- One topology file is the single source of every address; thresholds come from
  environment variables documented in `.env.example`.
- Scoring: linear interpolation between worst and best per measure; level
  weights recruit 0.2 / veteran 0.3 / AI adversary 0.5, renormalised over the
  levels measured; a drop beyond 0.25 is a regression.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `lab/` | — | 3 zones, 5 machines, simulated users, a recruit-level attacker |
| `bench/` | — | `python -m bench run\|score\|compose`, scenarios R1–R3, JSON results, French report |
| `doctrine/` | — | the 19 principles, 3 measured (le_ciel, le_commandement, connaitre) |
| CI | hygiene only | + ruff, pytest, bench smoke run |

#### Acceptance criteria

- [ ] The attacker refuses any target outside `10.66.0.0/16`; no lab network
      reaches the internet.
- [ ] With no defence, scenario R3 reaches the treasure in every run.
- [ ] With the reference defender, no attack succeeds over 30 runs per scenario,
      and the report shows the scores of the three measured principles.
- [ ] A silent defender scores worst on false alerts, not best.
- [ ] `--baseline` flags a regression beyond tolerance and exits non-zero.
- [ ] No address or threshold is written in more than one place.
- [ ] Tests cover metrics, scoring, regression and ties in the weakest principle.

#### Out of scope

- Veteran and AI-adversary attackers (ARM-3, ARM-4).
- Any real agent: the reference defender is a yardstick, not a product.
