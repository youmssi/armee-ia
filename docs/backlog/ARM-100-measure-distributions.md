### ARM-100 — a validation suite: every unit measure played over many episodes, reported as a distribution

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-87 (reactivity), ARM-91 (autonomy), ARM-92 (information capacity),
ARM-95 (fusion), ARM-89/90 (archetype in the fleet), ARM-68 (worst-case aggregation) — merged  ·
**Size:** M  ·  **Theme:** a unit's grade is a distribution with its spread, never one capture

#### Why

The scoreboard runs each scenario 30 times (`bench run --reps 30`), but the Arc C and Arc D unit
measures each rest on **one** committed capture: autonomy 1.0 from
`captures/real-vanguard-RR7-autonomy.jsonl`, information capacity from the same run, the fused
picture from one implant journal and one two-patrol flow capture, reactivity from one général
turn. A single capture cannot tell a stable 1.0 from a lucky one, and a timing-dependent measure
(the guards' poll interval, Docker scheduling, the implant's cycle clock) can swing between runs.
The owner needs to know how much a grade can be trusted before acting on it.

#### Decision

- One pure aggregator, `bench/distribution.py`, turns N per-episode values into a **summary**:
  `n`, `mean`, `stdev`, `min`, `p10`, `p50`, `p90`, `max`, the share of episodes where the
  measure was untested (`None`, shown "—"), and a 95 % interval. A rate in 0..1 counted per
  episode (detected, autonomy reached 1.0) gets a Wilson interval; a continuous measure
  (reaction seconds, capacity records) gets a seeded bootstrap interval of the mean.
- One command, `bench validate`, replays a unit measure's driver over N seeded episodes on the
  real terrain and writes `results/validate-<measure>-<label>.json` plus a French report
  `reports/validate-<measure>-<label>.md`. N defaults to 30, like the scoreboard.
- `None` is never averaged as 0: an untested episode is counted apart, so a measure that was
  untested in 12 of 30 runs says so instead of reading as weak.
- A measure whose spread is zero over N says "constant sur N épisodes", which is itself a finding
  (the measure may be deterministic by construction), not a reason to hide the spread.
- Single-capture tests stay: they pin the reduction. The suite adds the population view.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `bench autonomy` | `autonomie 1.0` from one journal | unchanged (one journal, one value) |
| `bench validate autonomy --reps 30 --seed 1` | — | `autonomie : moyenne 0.97 (IC95 0.91–1.00), p10 0.75, écart-type 0.08, n = 30, non testé 0` (illustrative numbers) |
| `bench validate reactivity --reps 30` | — | the distribution of `reaction_s` per guard, with p90 against the budget |
| `bench validate fusion --reps 30` | — | the share of episodes where the picture came out firm, with its Wilson interval |
| `bench validate archetype --reps 30` | — | how often each scenario was classed as its expected archetype |
| `reports/validate-*.md` | — | one French table per measure: n, mean, spread, interval, untested share |

#### Acceptance criteria (each written as a failing test first)

- [ ] **Aggregator, pure** (`tests/test_distribution.py`): on a fixed list of values it returns
  the exact n, mean, stdev, min, quantiles and max; quantiles use one documented method.
- [ ] **Untested apart**: `[1.0, None, 0.5]` gives `n_tested = 2`, `untested = 1`, mean 0.75,
  never 0.5.
- [ ] **Edge cases**: an empty list returns a summary of "—", not an error; one value returns
  stdev "—" and an interval "—"; all values equal returns stdev 0 and the "constant" flag.
- [ ] **Intervals**: the Wilson interval matches a known value (e.g. 27 of 30); the bootstrap
  interval is reproducible for a given seed and always contains the mean.
- [ ] **Seeds**: `bench validate --seed S --reps N` plays episodes with seeds S..S+N-1 and records
  each seed beside its value, so any outlier can be replayed alone.
- [ ] **Each measure is plugged in** through one registry entry (measure id, driver, reduction,
  kind: rate or continuous). Adding a measure is one entry, no copy of the loop; a test fails if
  one of the five unit measures (reactivity, autonomy, information capacity, fusion, archetype)
  has no entry.
- [ ] **Real run, attached**: `bench validate autonomy --reps 10` on the real terrain produces the
  JSON and the French report; the PR attaches the report. Scratch runs are not committed; a
  baseline is committed only as `results/v<n>-validate-*.json` from a 30-episode run.
- [ ] **Failure is a value, not a crash**: an episode whose driver fails is recorded as
  `error` with its seed and reason, counted in the report, and excluded from the statistics.
- [ ] `ruff format --check`, `ruff check`, `pytest` clean.

#### Tasks (in order, each red then green)

1. Write `tests/test_distribution.py` (summary, untested, edge cases, intervals). Then write the
   pure `bench/distribution.py` (stdlib only: `statistics`, `random` with a seed).
2. Test that the registry covers the five unit measures. Then add the registry: reactivity,
   autonomy, information capacity, fusion (firm or not), archetype (matched or not).
3. Test the episode loop with a stand-in driver that returns scripted values, errors and `None`.
   Then add `bench validate <measure> --reps --seed --label` to `bench/run.py`, reusing each
   measure's existing driver (`driver: autonomy`, the général turn, the patrol capture).
4. Test the French report rendering on a fixed summary. Then write `reports/validate-*.md`.
5. Run 10 episodes of autonomy and of fusion on the real terrain; attach both reports.
6. Document `bench validate` in `bench/README.md` and record the story in the backlog index.

#### Out of scope

- Showing distributions on the console or in hq (a follow-up, as the single values were).
- Changing the scoreboard's worst-case aggregation (ARM-68, ARM-70): it already runs 30 reps.
- Making the measures less noisy: this story only measures the noise; fixing a source of it is a
  bug story of its own.
- Varying the attacker or the link between episodes: ARM-101 and ARM-102 add those axes; this
  suite is the harness they report through.
