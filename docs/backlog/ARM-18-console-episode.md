### ARM-18 — Capture a run as an episode, and list the runs in the console

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-17 (merged)  ·  **Size:** M

#### Why

The console is to replay an attack over the map. A bench run keeps only the scores, not the
timeline the replay needs (the ground truth, the telemetry, the defender's decisions, in order).
This story captures a run whole as an *episode*, and surfaces the captured runs in the console, as
the foundation for the replay.

#### Decision

An episode artifact ([ADR-021](../adr/021-episode-artifact.md)): a pure
`build_episode(...)` and `python -m bench episode` that writes `episodes/<defense>-<scenario>.json`
from the same inputs the metrics read. Sample episodes (`none` and `reference`, synthetic
scenarios) are committed. The console loads and validates them and lists the runs; opening one to
replay it is the next story.

#### Behaviour

- `python -m bench episode --defense reference` captures each scenario once into `episodes/`.
- `build_episode` sorts events and ground truth by time and records `t0` / `duration_s`, so the
  console has a clock; it refuses a run with no ground truth (the attack did not run).
- The console's home page lists every captured run with its scenario, level, defence, duration,
  whether it was detected, and whether the attacker was held or got in.

#### Acceptance

- A failing test first: `build_episode` and the console's `RunsList` do not exist.
- `build_episode` is pure and unit-tested (ordering, span, refusal on empty ground truth).
- `RunsList` is tested with Vitest (a row per episode, the outcome shown, an empty state).
- `ruff`/`pytest` green; the console's lint, tests and build green.
- Visual check: the console shows the map and a "Runs capturés" table; a defended run reads
  *tenu/détecté* where the same scenario without defence reads *compromis*.

#### Next

- ARM-19: open an episode and replay it on the map — a timeline scrubber, the nodes lighting up
  (compromised, isolated, detained), the attacker's path advancing.
