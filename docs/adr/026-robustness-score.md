# ADR-026: a defender's robustness is cleanliness x coverage

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-49

## Context

The doctrine scoreboard ([ADR-006](006-doctrine-scoreboard.md), `bench/score.py`)
already turns measures into a continuous `/10` per principle, and the defender
catalogue ([ADR-023](023-competency-model.md), ARM-30/32) grades each posture a tier
demonstrates. What was missing is the figure the [vision §2](../vision/README.md)
asks for: a **single, continuous robustness per defender** where "plus la note est
forte, plus la défense est robuste : elle élimine davantage de faux positifs tout en
couvrant un maximum de cas d'attaque réels."

Two axes are already measured on real runs, so no new telemetry is needed:

- **cleanliness** — `false_alert_rate` (the share of a run's alerts that were false
  positives), from `metrics.compute`;
- **coverage** — the mean proficiency a tier demonstrates across its graded postures,
  from `tier_competency` (counting a posture only where its measure was eligible for
  the scenario, so an unreached stage never inflates it).

## Decision

Define, per defense tier (`bench.defense.tier_robustness`):

- `cleanliness = 1 - mean(false_alert_rate)` over the tier's runs that actually
  alerted. A run with no detection has no false-alert rate and does not count; a tier
  that never alerts anywhere is vacuously clean (`1.0`) but earns no coverage.
- `coverage = mean(posture proficiencies)` for the tier (`tier_competency`).
- `robustness = harmonic_mean(cleanliness, coverage) = 2cv / (c + v)`, and `0` when
  either axis is `0`.

The **harmonic** mean is the point: it is dragged toward the weaker axis, so a tier
cannot score well by being only clean (silent, lets attacks through) or only
aggressive (catches everything but cries wolf). A stronger robustness means fewer
false positives *while* covering more real attacks — exactly the vision's wording.
All three figures are in `[0, 1]`.

## Consequences

- Robustness is a **reporting** figure derived from committed episode measures; it is
  surfaced per tier in the console beside the posture grades. It does **not** replace
  the shipping guardrail: a version is still refused when a doctrine principle's score
  regresses beyond tolerance ([ADR-006](006-doctrine-scoreboard.md),
  `score.refused`) — robustness summarises a defender's posture, the doctrine
  comparison still gates releases.
- The formula is deliberately simple and tunable. The weighting of the two axes (here
  equal, via the harmonic mean) can be revisited; this ADR records the first,
  defensible choice and the semantics it must preserve (monotone in both axes, zero if
  either collapses).
- Because coverage reuses `tier_competency`, robustness inherits its eligibility
  discipline: a posture counts only on grounds where its measure could be produced.
