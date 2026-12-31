### ARM-65 — distinguer des gains serrés: stolen time graded on its magnitude

**Type:** refactor  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-49 (robustness), ARM-63 (breadth-aware coverage), ARM-13 (tarpit), ADR-026  ·  **Size:** S  ·
**Theme:** [vision §2](../vision/README.md) — the second half: "distinguer des gains serrés"

#### Why

ARM-63/64 delivered the first half of vision §2 ("progresser sans plafonner"). The second half —
telling close gains apart — was blocked by a binary grade: the exhaustion posture (`D-EPUISER`) read
`1.0` for *any* hold and `0.0` for none, so a tarpit that steals two seconds and one that steals
twenty scored identically. The score had no resolution on how much of the attacker's time was stolen.

#### What

- **bench/defense.py** a third grade, `scaled`: `proficiency = value / (value + budget)` — a
  saturating curve, `0` at `0`, `0.5` at `budget`, climbing with diminishing returns so a larger
  hold always scores strictly higher without ever flat-topping. `check_integrity` requires a numeric
  `budget` on any `scaled` method.
- **bench/defense_catalogue.yaml** `D-EPUISER` moves from `held` to `scaled` with `budget: 10` —
  grounded in the scanner's own patience (`ensnare.py` reads the tarpit for a 10 s budget before
  giving up), so 10 s of stolen time is the half-way mark.
- **bench/competency.snapshot.json** regenerated. `ratio` and `held` are untouched.

#### Behaviour (proven visually, grounded in the real captures)

The real tarpit captures hold the scanner ≈10.5 s (its full 10 s budget plus overhead), so epuiser
now reads `0.51` instead of a flat `1.0`:

| tier | epuiser | couverture | robustesse (était) |
| --- | --- | --- | --- |
| none | — | 0.00 | 0.00 (0.00) |
| reference | 0.51 | 0.75 | 0.86 (0.91) |
| vanguard | 0.51 | 0.92 | 0.96 (1.00) |

Both defended tiers drop below `1.0` and keep headroom on the exhaustion axis: a tarpit that held a
more patient adversary longer would score higher. The console's EPUISER column renders `0.51`
(sub-mastery) where it read a flat green `1.00`.

#### Acceptance

- Red-first: `tests/test_defense.py::test_scaled_grade_rewards_the_magnitude_of_the_hold` (0 → 0,
  10 s → 0.5, 30 s → 0.75, a longer hold strictly above a shorter one). The binary-grade test is
  replaced; the ARM-63 breadth and ARM-64 full-breadth tests updated for the saturating grade.
- `ruff check`, `ruff format --check`, `pytest` 194 clean. Snapshot drift guard passes.
- `console` lint + test (`vitest` 46) + build clean.
- Real proof: snapshot regenerated from the committed captures; robustness table screenshotted
  (epuiser 0.51; vanguard 0.96 / reference 0.86 / none 0.00).

#### Scope / not yet

- Amends ADR-026 (adds the `scaled` grade); no new ADR.
- Only `D-EPUISER` is a quantity posture today, so it is the only `scaled` method. Isolation *speed*
  (`isolation_time_s`) is another close-gain axis, but it would need a tier-level aggregation choice
  (best vs mean) — a separate story.
