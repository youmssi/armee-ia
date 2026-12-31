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

## Revision (ARM-63): coverage is breadth over the whole catalogue

The first definition took `coverage = mean(posture proficiencies)` over the postures a
tier *demonstrated*. That let a narrow tier saturate: on the captured runs both
`reference` and `vanguard` reached robustness `1.0` — a plateau the [vision §2](../vision/README.md)
explicitly argues against ("plus la note est forte, plus la défense est robuste", a
score an army should keep pushing).

Coverage is now **breadth over the full catalogue**:

- `coverage = sum(posture proficiencies) / total postures in the catalogue`.

A posture a tier never demonstrates contributes `0` to its breadth, so only a tier that
fields *every* posture saturates coverage. cleanliness, the harmonic mean, and the
eligibility discipline are unchanged. The result: `reference` (5 of 6 postures) scores
`coverage 0.83 / robustness 0.91`, `vanguard` (4 of 6) `0.67 / 0.80` — distinct,
sub-`1.0`, each with room to grow as the army broadens. The catalogue is the yardstick,
so adding a posture dilutes every tier's coverage until it is fielded: the metric
rewards broadening the army, not only deepening a few postures.

## Revision (ARM-65): quantity postures are graded on magnitude, not mere presence

The posture grades were binary where the measure is a quantity: the exhaustion posture
(`D-EPUISER`, `detained_s`) scored `1.0` for *any* hold and `0.0` for none. That hides the
vision's "distinguer des gains serrés": a tarpit that steals two seconds and one that steals
twenty score identically.

A third grade, `scaled`, grades such a posture on its magnitude with a saturating curve:

- `proficiency = value / (value + budget)`.

It is `0` at `0`, `0.5` at `budget`, and climbs toward `1` with diminishing returns — so a
larger hold always scores strictly higher, but no finite hold flat-tops. `budget` is a
grounding scale in the measure's own unit, recorded on the method. For `D-EPUISER` it is the
scanner's own patience: `ensnare.py` reads the tarpit for a `budget` of 10 s before giving up,
so 10 s of stolen time is the half-way mark and the real captures (≈10.5 s) read `0.51`. The
army's tarpit is effective, with the metric now rewarding holding a more patient adversary
longer. This re-opens headroom on the exhaustion axis: `vanguard` reads `0.96` and `reference`
`0.86`, both below `1.0`, each improvable by stealing more time.

`ratio` and `held` are unchanged; `scaled` is opt-in per method via the `budget` field, and
`check_integrity` requires a numeric budget wherever it is used.

## Revision (ARM-66): a seventh posture grows the catalogue, and the sentinel is graded

Beacon sensing (`D-CIEL`, ADR-014) becomes the seventh posture, which widens the breadth
denominator (ARM-63) from six to seven. Because coverage is breadth over the *whole*
catalogue, adding a posture no tier below the sentinel fields re-opens headroom for every
tier: `reference` reads `coverage 0.65 / robustness 0.78`, `vanguard` `0.79 / 0.88`, and the
newly graded `sentinel` — the only tier that runs the patrol — `0.93 / 0.96`, none saturating.
The sentinel enters the table as the breadth leader (all seven postures on real captures); the
ordering none < reference < vanguard < sentinel holds on both axes, the metric still rewarding
a broader army over a narrower one.

## Revision (ARM-67): speed of response, graded only where it is decisive

Early isolation (`D-CHASSE`) was binary — a tier isolates the foothold before it moves, or it
does not. But on the stealthy Caldera pivot the sentinel isolates in half a second (it heard
the beacon) while the vanguard takes fifty, and both read a flat `1.0`. An eighth posture,
`D-VITESSE` (speed of response), grades that gap with a new `decay` grade on `isolation_time_s`:
`proficiency = budget / (value + budget)`, `1.0` at an instant and `0.5` at `budget` (5 s), so a
quicker response scores strictly higher.

Speed is not decisive everywhere: on a noisy brute-force every tier isolates fast, and because
`tier_competency` took a tier's *best* run per posture, grading speed there would let the easy
ground mask the gap the pivot reveals. ARM-67 handled this with a per-posture `grounds` field — the
only scenarios where a posture is graded — and `D-VITESSE` named only the Caldera pivot. ARM-68
replaces that workaround with a general rule (below).

## Revision (ARM-68): a posture's proficiency is its worst showing, not its best

`tier_competency` now takes the **worst** demonstrated proficiency per posture across the grounds
that test it, not the best. A posture is mastered only if it holds on *every* ground: a tier strong
on an easy scenario but defeated on a hard one has not mastered it. This is the honest reading of a
defence — the army must hold on all terrains, not just its favourite.

Worst-case also makes the `grounds` workaround unnecessary and it is removed: a posture is graded on
every eligible ground, because an easy run can no longer mask a hard one (the hard one is the worst
and so the one taken). `D-VITESSE` drops its `grounds` and is graded wherever a tier isolates.

The effect is sharpest on `reference`, the one tier that is inconsistent: it holds deception and
exhaustion everywhere but is compromised on the real pivot (`RR3`) and blind to valid-account abuse
(`V2`), so its worst showing on detection, early isolation and treasure protection is `0`. Its
coverage falls from `0.56` to `0.22` and robustness from `0.78` to `0.36`. `vanguard` (`0.70 /
0.82`) and `sentinel` (`0.93 / 0.96`) are unchanged — they hold every posture on every ground they
run, so their worst equals their best. The ordering none < reference < vanguard < sentinel holds on
both axes, now rewarding a tier that is *reliable* across terrains over one that merely peaks on an
easy one.

## Revision (ARM-69): a ninth posture — locking the gate

The catalogue grows to nine with `D-VERROU` (`intruder_locked_out`, a `held` grade on the
`R2-password-guessing` ground). It scores whether a named password-guesser was actually *shut out*
of the entry host, not merely named. The defender already names a guesser after a burst of failed
logins and writes its address into the isolation order (the `password_guessing` rule); a guard on
the entry host then drops that source. But a tier whose shield covers only the treasure has no
guard on the entry host, so the order is written yet never enforced and the guesser logs in all the
same — on the real `RR2` capture, `reference` names the guesser at `16s` but it still logs in at
`57s`. So `intruder_locked_out` reads `1.0` only when no named guesser gets a login past a short
settle window after it was named: `none` `—` (never names one), `reference` `0.0` (named, not
enforced), `vanguard` and `sentinel` `1.0` (the guard mesh shuts the gate). The denominator for
coverage is now nine; adding a posture the lesser tiers do not hold re-opens headroom, as ARM-63
and ARM-66 did.

## Revision (ARM-70): a defeat on a harder adversary costs less

The worst showing is now weighted by the **difficulty** of the ground it was on. A tier is expected
to hold the easy ground outright, so a recruit shortfall counts in full; being beaten by a
sophisticated adversary is more forgivable, so a harder ground discounts the gap: the adjusted
proficiency is `1 - (1 - p) * cost(level)`, with `cost` `1.0` for recruit, `0.75` for veteran, and
`0.6` for the elite / AI adversary. The worst of the adjusted showings is the tier's proficiency.

Difficulty forgives a *defeat*, not an *absence*. If a tier never demonstrates a posture — its best
showing across every ground is zero — there is no capability to forgive, so it stays at its raw
worst (zero). This keeps the breadth story (ARM-63/66) honest: `vanguard`, which runs no patrol,
still reads `0.00` on beacon sensing, not a softened score for merely having faced the Caldera
adversary. But where a tier *has* shown a capability and is then beaten on a hard ground, the defeat
is softened: `vanguard` isolates the recruit decoy in a flash yet is slow on the AI pivot, so its
speed reads `0.45` (not `0.09`); `reference` detects every recruit scenario and is blind only to
veteran valid-account abuse, so its detection reads `0.25` (not `0`). Its recruit-ground defeats
(the real pivot) stay at zero. Coverage: none `0.00`, reference `0.23`, vanguard `0.77`, sentinel
`0.94`; the none < reference < vanguard < sentinel ordering holds on both axes, now reading a tier's
record against how hard each fight was.

## Revision (ARM-71): the console explains each worst-case score

The scoring is unchanged; the snapshot now carries, per tier and posture, the **provenance** of the
worst-case score — the decisive ground that set it, that ground's level, and whether the score is a
*structural gap* (a capability never demonstrated) or a *hard-fought defeat* (beaten where the tier
has otherwise shown the capability). `tier_competency_detail` returns this alongside the score;
`tier_competency` derives the score from it, so there is one aggregation. The console sets a
structural gap apart from a defeat — a `0.00` the tier never earned reads dimmed and italic, a
`0.00` it was beaten into reads upright, and a hover names the decisive ground — so a reader can
tell "no patrol, no beacon sensing" from "has it, lost the hard fight".
