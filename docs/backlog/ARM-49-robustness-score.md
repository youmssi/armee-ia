### ARM-49 — a continuous robustness score per defender

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-32 (defender grades)  ·  **Size:** M  ·
**Theme:** [vision §2](../vision/README.md) — la philosophie de notation

#### Why

The vision asks for a figure the operator can read at a glance: "plus la note est forte,
plus la défense est robuste : elle élimine davantage de faux positifs tout en couvrant un
maximum de cas d'attaque réels." The scoreboard already scores doctrine principles, and
the defender catalogue grades each posture, but there was no single robustness per
defender tier coupling those two concerns.

#### What

- `bench.defense.tier_robustness` ([ADR-026](../adr/026-robustness-score.md)): per tier, a
  continuous `[0,1]` = the **harmonic mean** of
  - **cleanliness** = `1 - mean(false_alert_rate)` over the tier's runs that alerted, and
  - **coverage** = the tier's mean posture proficiency (`tier_competency`).

  Harmonic, so a tier cannot score well by being only clean (silent) or only aggressive
  (noisy): a stronger score means fewer false positives *while* covering more real attacks.
  `0` when either axis is `0`.
- The console snapshot carries each tier's `robustness` / `cleanliness` / `coverage`
  (`console_data._defender_grades`), surfaced as a **Robustesse** column in the defender
  panel with the two axes beneath it.

#### Behaviour

- On the captured runs, `none` reads robustness **0.00** (propreté 1.00 · couverture 0.00
  — clean but stops nothing), while the defended tiers read **1.00**.

#### Acceptance

- Python: `tier_robustness` tests (clean > noisy > silent; harmonic edge: coverage 0 →
  robustness 0 however clean). Snapshot guard regenerated. Console: a Competency test
  asserts the per-tier robustness and its axes. `pytest`, `ruff`, `vitest`, `eslint` clean.
- Real proof: the console robustness column captured from the committed snapshot.

#### Scope / not yet

- A **reporting** figure; it does not replace the shipping guardrail — a version is still
  refused when a doctrine principle regresses beyond tolerance (ADR-006). The equal
  weighting of the two axes is tunable (ADR-026).

#### Next

- Feed robustness from more varied runs (noisier grounds) so the figure spreads below 1.0
  and distinguishes close tiers — vision §2's "progresser sans plafonner".
