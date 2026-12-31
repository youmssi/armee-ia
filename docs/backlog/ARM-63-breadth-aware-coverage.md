### ARM-63 — breadth-aware robustness coverage: progresser sans plafonner

**Type:** refactor  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-49 (robustness score), ADR-026  ·  **Size:** S  ·
**Theme:** [vision §2](../vision/README.md) — "plus la note est forte, plus la défense est robuste" — and the headroom to keep improving

#### Why

ARM-49 gave each defender a single robustness in `[0, 1]` (cleanliness x coverage, harmonic
mean). But `coverage` was the **mean over the postures a tier demonstrated** — so a tier that
mastered every posture it happened to field scored `1.0`, however narrow that field. On the
captured runs both `reference` and `vanguard` sat at robustness `1.0`: a plateau. The vision asks
for a score an army can keep pushing — one that only saturates when the army is genuinely complete,
and that distinguishes a broad defender from a narrow one.

#### What

- **bench** `tier_robustness` now computes `coverage = sum(posture proficiencies) / total postures
  in the catalogue` — breadth over the **whole** army, not the mean over the slice a tier was
  measured on. A posture a tier never demonstrates counts as `0` toward its breadth, so only a tier
  that fields *every* posture saturates coverage. cleanliness, the harmonic mean, and the
  eligibility discipline (a posture counts only where its measure was eligible) are unchanged.
- **console** copy under *Proficiency démontrée par tier* now states coverage as "postures
  maîtrisées sur l'ensemble des postures de l'armée", and that only an army holding every posture
  saturates it. The snapshot is regenerated.

#### Behaviour (proven visually, regenerated snapshot)

With six postures in the catalogue, the plateau is gone:

| tier | postures held | couverture | robustesse |
| --- | --- | --- | --- |
| none | 0/6 | 0.00 | 0.00 |
| reference | 5/6 (pas de coupe-feu) | 0.83 | 0.91 |
| vanguard | 4/6 (pas de leurre ni epuiser) | 0.67 | 0.80 |

Reference and vanguard are now distinct, both sub-`1.0`, each with visible room to grow — the
console table's "—" cells name exactly the postures each tier has yet to field.

#### Acceptance

- Red-first: `tests/test_defense.py::test_coverage_is_breadth_over_the_whole_catalogue` (a broad
  tier saturates coverage, a two-posture tier scores `2/total`, only full breadth + clean reaches
  robustness `1.0`). The existing coupling test's coverage-magnitude asserts updated to breadth
  semantics. `ruff check`, `ruff format --check`, `pytest` 192 → 193 clean.
- `console` lint + test (`vitest` 46) + build clean; snapshot regenerated via `python -m bench
  console-data` and the drift guard (`tests/test_console_data.py`) passes.
- Real proof: console served from the regenerated snapshot, robustness table screenshotted
  (reference 0.91 / vanguard 0.80 / none 0.00).

#### Scope / not yet

- Amends ADR-026 (coverage denominator); no new ADR.
- The catalogue is the breadth yardstick: as the army adds postures, every tier's coverage dilutes
  until it fields them — which is the intended pressure to broaden, not just deepen.
