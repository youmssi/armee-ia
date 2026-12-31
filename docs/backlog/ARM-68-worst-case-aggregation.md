### ARM-68 — a tier must hold on every ground: worst-case aggregation

**Type:** refactor  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-49 (robustness), ARM-63 (breadth), ARM-67 (grounds workaround), ADR-026  ·  **Size:** S  ·
**Theme:** [vision §2](../vision/README.md) — a more honest robustness: reliable across terrains, not peaking on an easy one

#### Why

`tier_competency` took a tier's **best** run per posture. That let a tier look like it mastered a
posture it only managed on an easy ground, and it forced ARM-67 to bolt a per-posture `grounds`
restriction onto the speed posture so the easy decoy run would not mask the slow pivot. The deeper
fix is to change the aggregation itself.

#### What

- **bench/defense.py** `tier_competency` now takes the **worst** (`min`) demonstrated proficiency
  per posture across the grounds that test it — a posture is mastered only if it holds on every
  ground. The `grounds` workaround is removed (worst-case supersedes it): a posture is graded on
  every eligible ground, because the hard one is the worst and so the one taken.
- **bench/defense_catalogue.yaml** `D-VITESSE` drops `grounds`; the grade semantics are unchanged.
- **bench/competency.snapshot.json** regenerated — no new capture.

#### Behaviour (from the committed real captures)

Worst-case is sharpest on `reference`, the one inconsistent tier:

| tier | couverture (était) | robustesse (était) | note |
| --- | --- | --- | --- |
| none | 0.00 | 0.00 | — |
| reference | 0.22 (0.56) | 0.36 (0.78) | compromised on the real pivot, blind to valid-account abuse |
| vanguard | 0.70 (0.70) | 0.82 (0.82) | holds every posture on every ground it runs |
| sentinel | 0.93 (0.93) | 0.96 (0.96) | unchanged — worst equals best |

`vanguard` and `sentinel` are untouched: they hold every posture on every ground, so their worst
equals their best. `reference` collapses because it holds deception and exhaustion everywhere but is
defeated on the hard grounds (detection, early isolation and treasure protection each fall to `0`).
The ordering none < reference < vanguard < sentinel holds on both axes, now rewarding reliability
across terrains over a peak on an easy one.

#### Acceptance

- Red-first: `tests/test_defense.py::test_tier_grading_takes_the_worst_demonstrated_on_an_eligible_ground`
  (a tier that detects on one scenario but is blind on another scores `0`, not `1`).
- The ARM-67 speed test is rewritten: speed is now graded on every ground that isolates, the slow
  pivot run is a tier's worst, and the sentinel still scores far above the vanguard — without the
  `grounds` restriction.
- `ruff check`, `ruff format --check`, `pytest` 198 clean. Snapshot drift guard passes.
- `console` lint + test (`vitest` 46) + build clean; the proficiency table shows reference's
  collapse (screenshotted).

#### Scope / not yet

- Amends ADR-026 (worst-case replaces best-run and the `grounds` workaround); no new ADR.
- Worst-case is unweighted across grounds. A ground-difficulty weighting (so a loss on a veteran
  scenario costs less than one on a recruit scenario) is a possible later refinement, not taken here.
