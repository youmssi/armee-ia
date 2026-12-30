### ARM-57 — the général over the whole battlefield (fleet view)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-55 (per-run summary), ARM-56 (command view)  ·  **Size:** S  ·
**Theme:** [vision §1](../vision/README.md) — the command view / the army's hierarchy

#### Why

The command view (ARM-56) surveys *one* run. The général commands the whole army: they want
the battlefield at a glance — how many runs are in flight, how many still live, the total
activity, and how the runs split across scenarios and defenses. That is the top of the
hierarchy the per-run roll-up sits under.

#### What

- `Hub.Fleet()` aggregates every run into a `FleetSummary`: run counts (total, running, done),
  total events, and the runs `byScenario` and `byDefense`. `GET /v1/summary` returns it.
- `useHqFleet(url)` polls it (fetcher injectable); `FleetRollup` renders **« Vue du général —
  le champ de bataille »**: the four totals as stat tiles, then the runs by scenario and by
  defense as sorted chips. Shown above the live map; quiet when hq is unreachable or empty.

#### Behaviour

- Three runs (two live, one done) across R1/R2/R3 and none/vanguard → `3 runs · 2 en cours ·
  1 terminés · 26 événements`, chips `R1-scan 1 · R2 1 · R3 1` and `vanguard 2 · none 1`.

#### Acceptance

- Go tests: `Fleet` aggregates counts, running/done split, events, and the two breakdowns
  through the endpoint; an empty hub returns zeroes. A console test (injected fetcher) asserts
  the totals, the sorted chips, and that an unreachable/empty hq renders nothing. `go test`,
  `gofmt`, `go vet`, `vitest`, `eslint`, `tsc` clean.
- Real proof: hq run locally with three runs; the console (with `NEXT_PUBLIC_HQ_URL`) shows the
  fleet roll-up live.

#### Scope / not yet

- No ADR — extends the hq live-stream epic (ADR-025) and the console.
- The roll-up counts runs and events; a *fleet-wide outcome* view (how many breaches were
  contained, treasure held) waits on carrying each run's measures through hq, which needs the
  bench to emit them — a lab run.
