### ARM-101 — a varied, parametric attacker, so the archetype is read from what the defence saw, not from the attacker's own label

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-78 (the spy), ARM-79 (archetype), ARM-89 (archetype in the fleet),
ARM-90 (Caldera classed by plan), ARM-100 (validation suite, for the population report) — merged
except ARM-100  ·
**Size:** L  ·  **Theme:** the archetype classifier is tested on intruders it was not built from

#### Why

`bench/implant.archetype()` names an intruder *soldat* or *éclaireur* from the phases in the
attacker's own ground truth (`lateral_movement`, `objective`, `command_and_control`). Each
archetype comes from exactly one scripted attacker that writes exactly those phases: `spy.py`
writes a call home and nothing else, `intrude.py` writes the pivot, and the Caldera adversary is
classed by its planned phases (ARM-90). The classifier is therefore checked against the very
labels the scripts were written to produce: it cannot be wrong on today's lab, so passing tells
the owner nothing about a real intruder that mixes behaviours. The test is circular.

#### Decision

Three changes, kept apart so none can grade itself:

1. **A parametric attacker profile.** The lab attacker becomes a profile sampled from a seed: how
   it gets in (a handed credential or guessing), how long it waits before acting, whether and how
   often it calls home (with jitter), how wide its local reconnaissance is, whether and when it
   moves laterally, and its pacing (a burst or low and slow). A profile only recombines the
   actions the lab attackers already perform against the lab's own machines (`lab/real/attacker`,
   Caldera): no new offensive technique, and everything stays inside `lab/` (AGENTS.md rule 12).
2. **The truth comes from the profile, not from the script's log.** The episode records the
   sampled profile; the expected archetype is derived from the profile's parameters by the
   owner's rule (ARM-90: a planned lateral move makes a soldat, even if it is stopped first; a call
   home without a planned move makes an éclaireur; neither is no implant). The attacker's own
   `attack_step` phases stay in the episode as evidence, but no longer decide the label.
3. **An observed classifier reads only the defence's side.** `observed_archetype(events)` reads
   what the army itself recorded (the patrol's beacons and flows, the defender's detections, the
   guards' enforcement events) and never the attacker's ground truth. It is scored against the
   expected archetype over a population of profiles, with a confusion matrix.

Named mixed profiles are always in the population, beside the random ones, because they are where
a classifier breaks: a scout that pivots late, a soldier that calls home first, a pivot with no
call home, and a quiet login that does nothing at all.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `bench/scenarios-real.yaml` | one script per archetype (`RR3-pivot`, `RR6-spy`) | those stay; plus `RR8-varied` with `profiles: N` and a seed, and the named mixed profiles |
| episode | attacker phases only | the sampled profile and its expected archetype, plus the phases |
| `bench/implant.py` | `archetype(groundtruth, intent)` | unchanged (ground truth view) plus `observed_archetype(events)` (defence view) |
| `bench validate archetype` (ARM-100) | match rate on two scripts | confusion matrix over N profiles: expected vs observed, per class, with the mixed profiles listed by name |
| hq fleet view / console badge | archetype from ground truth | unchanged in this story |

#### Acceptance criteria (each written as a failing test first)

- [ ] **Profile sampling is seeded and bounded** (`tests/test_attacker_profile.py`): the same seed
  gives the same profile; every parameter stays inside its declared range; the declared ranges
  live in one file.
- [ ] **Expected archetype from the profile**: a profile with a planned lateral move is soldat; a
  call home without a planned move is éclaireur; neither is no implant; the four named mixed
  profiles get the class the rule gives them.
- [ ] **The observed classifier never reads ground truth**: a test feeds it an event list with
  every attacker `attack_step` removed and gets the same answer as with them; a test fails if
  `observed_archetype` imports or touches the ground-truth reader.
- [ ] **Not circular**: on a population where the attacker's logged phases are deliberately
  scrambled, the expected archetype (from the profile) and the observed one (from the defence)
  are unchanged.
- [ ] **Confusion matrix**: on a fixed list of (expected, observed) pairs it returns the exact
  matrix, per-class precision and recall, and lists each disagreement with its seed.
- [ ] **Edge cases**: a profile the defence never saw (no event at all) is observed as "no
  implant" and counted as a miss, not dropped; a run that errored is reported apart.
- [ ] **Real population, attached**: `RR8-varied` with 20 profiles at sentinel on the real terrain
  produces the matrix; the PR attaches the French report. The result is reported as it comes out,
  misses included; a low score is a finding, not a failure of this story.
- [ ] **Lab-only**: the profile driver refuses to run outside the lab network declared in the
  topology (a test with a non-lab target fails fast).
- [ ] `ruff format --check`, `ruff check`, `pytest` clean.

#### Tasks (in order, each red then green)

1. Test seeded sampling and ranges. Then add the profile schema and ranges (one YAML file under
   `lab/real/attacker/`) and a pure sampler.
2. Test the expected-archetype rule on the named profiles. Then add the pure rule beside
   `archetype()` in `bench/implant.py`, reusing its phase constants.
3. Test `observed_archetype` on hand-built event lists, including the scrambled and empty cases.
   Then write it from the patrol, defender and guard event types the bench already reads.
4. Test the confusion matrix. Then add it to `bench/implant.py` and plug archetype into the
   ARM-100 registry as a categorical measure.
5. Add the profile driver to `lab/real/attacker` by composing the existing actions (guessing or
   handed login, the spy's call home, the pivot), with the lab-network guard; add `RR8-varied` to
   `bench/scenarios-real.yaml`.
6. Run 20 profiles at sentinel; attach the report; record the story in the backlog index.

#### Out of scope

- Switching the hq fleet view and the console badge to the observed classifier: once the matrix
  shows how far it can be trusted, a follow-up decides.
- Learned classification; the observed classifier stays rule-based and legible, as fusion did.
- New attack techniques or third-party tools beyond those the lab already runs.
- A third archetype for mixed intruders: the population will show whether two classes are
  enough; if not, that is a product decision for a later story.
