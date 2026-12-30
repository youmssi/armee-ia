# ADR-021: A run captured whole — the episode artifact

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-18

## Context

The console (ADR-020) is to replay an attack over the terrain map — the defence and the intrusion
lighting up over the nodes as time passes. A bench run keeps only the scores
(`results/*.json`): the per-measure values, not the timeline. The raw material for a replay — the
ground truth, every machine's telemetry and the defender's decisions, each with a timestamp — is
written during a run into `runtime/events` and `runtime/groundtruth`, then discarded when the run
ends. So the console had nothing to replay.

## Options considered

1. **One self-contained episode artifact per run (chosen).** A single JSON holding the run's
   metadata, the ground truth, the ordered events and the scores it produced, assembled from the
   same inputs the metrics read. `python -m bench episode` captures one, and a handful of samples
   are committed so the console (and its tests) have data without running the lab.
2. **Persist the raw per-host JSONL.** The console would reassemble a run from many files and
   recompute what the metrics already know. More files, more drift, logic duplicated.
3. **Fold the timeline into `results/*.json`.** Conflates the score (small, compared across runs,
   committed as the doctrine baseline) with the timeline (large, per-run), and bloats every
   results file whether or not anyone replays it.
4. **A database.** Overkill for a file-first, air-gapped project; nothing yet needs queries.

## Decision

`bench/episode.py` exposes a pure `build_episode(scenario, level, defense, seed, events,
groundtruth, measures)` that assembles one run into:

```
{ scenario, level, defense, seed, t0, duration_s, groundtruth[], events[], measures{}, generated }
```

`t0` is the first thing that happened and `duration_s` spans to the last, so the console has a
clock. The events and the ground truth are sorted by time, ready to replay. Because the episode is
built from the very inputs `metrics.compute` reads, it can never disagree with the score it
carries.

`python -m bench episode --defense <tier>` runs each scenario once in the lab and writes
`episodes/<defense>-<scenario>.json`. Sample episodes for `none` and `reference` across the
synthetic scenarios are committed (regenerable at any time), so the console renders real runs with
no lab required. The console validates them at its filesystem boundary (Zod) and lists them; a
later story opens one and replays it on the map.

## Consequences

- **The console has real data now**, and its CI needs no container engine — it reads the committed
  samples.
- **One source for a run's score and its story.** The episode and the doctrine score are built
  from the same events, so they always agree.
- **The samples are fixtures.** If the event schema changes, they are regenerated with `bench
  episode`, like the committed bench reports and results.
- **A representative run, not a distribution.** An episode is one run (one seed), chosen to be
  watched; the doctrine still scores over many runs. The two answer different questions — "what
  happened, step by step" versus "how well, on average."
