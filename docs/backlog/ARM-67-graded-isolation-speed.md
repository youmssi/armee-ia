### ARM-67 — distinguer les gains serrés sur le temps: isolation speed graded

**Type:** feat  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-49 (robustness), ARM-63 (breadth), ARM-65 (magnitude grading), ARM-66 (sentinel), ADR-026  ·  **Size:** S  ·
**Theme:** [vision §2](../vision/README.md) — "distinguer des gains serrés", applied to the time axis

#### Why

Early isolation (`D-CHASSE`) is binary: a tier isolates the foothold before it moves, or it does
not. On the stealthy Caldera pivot the sentinel isolates in **0.5 s** (it heard the beacon, ARM-66)
while the vanguard takes **50 s** — yet both read a flat `isolated_before_move = 1.0`. The 100×
speed gap, the whole value of early sensing, was invisible in the score.

#### What

- **bench/defense.py** a fourth grade, `decay`: `proficiency = budget / (value + budget)` — a
  decaying curve, `1.0` at an instant and `0.5` at `budget`, so a quicker response scores strictly
  higher. And an optional per-posture `grounds`: the only scenarios where a posture is graded (a
  measure a scenario reports but on which the posture is not decisive is not counted there).
- **bench/defense_catalogue.yaml** an eighth posture, `D-VITESSE` (speed of response), graded
  `decay` on `isolation_time_s` with `budget: 5`, `grounds: [RRC-caldera-pivot]`.
- **bench/competency.snapshot.json** regenerated from the *existing* captures — no new capture: the
  isolation timings were already recorded (`ratio`/`held`/`scaled` and every other posture
  unchanged).

#### Behaviour (from the committed real captures)

Graded only on the decisive ground, the speed posture tells the two containment tiers apart:

| tier | vitesse | chasse | couverture | robustesse |
| --- | --- | --- | --- | --- |
| none | — | — | 0.00 | 0.00 |
| reference | — | 1.00 | 0.56 | 0.72 |
| vanguard | 0.09 | 1.00 | 0.70 | 0.82 |
| sentinel | 0.91 | 1.00 | 0.93 | 0.96 |

Both the sentinel and the vanguard still master early isolation (`chasse 1.0`); speed is the finer
distinction — `sentinel 0.91` (prompt) beside `vanguard 0.09` (slow), reference `—` (never ran the
pivot). The eighth posture widens the breadth denominator, so headroom re-opens for every tier.

#### Why grounds-restricted

`tier_competency` takes a tier's *best* run per posture. On the easy decoy scenario every tier
isolates in ~0.08 s, so grading speed everywhere would score all tiers ~1.0 and hide the gap the
pivot reveals. Restricting `D-VITESSE` to the Caldera pivot is the honest scope: speed is a
differentiator only where early sensing matters. (The alternative — changing the aggregation to
worst-case or mean across scenarios — would touch every posture and is a larger, separate change.)

#### Acceptance

- Red-first: `tests/test_defense.py::test_decay_grade_rewards_the_speed_of_the_response` (0 s → 1.0,
  5 s → 0.5, 15 s → 0.25, a faster isolation strictly above a slower one), and
  `tests/test_console_data.py::test_speed_posture_tells_the_sentinel_from_the_vanguard_on_the_pivot`.
- `ruff check`, `ruff format --check`, `pytest` 198 clean. Snapshot drift guard passes.
- `console` lint + test (`vitest` 46) + build clean; the Vitesse column renders from the snapshot
  (screenshotted: sentinel 0.91 vs vanguard 0.09).

#### Scope / not yet

- Amends ADR-026 (adds the `decay` grade and per-posture `grounds`); no new ADR.
- `D-VITESSE` is graded on a single decisive ground today. A general worst-case/mean aggregation
  across grounds — so speed counts everywhere without the easy ground masking it — is the larger
  follow-up this story deliberately sets aside.
