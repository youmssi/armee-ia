### ARM-56 — the général's command view in the console

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-55 (hq run summary), ARM-45/46 (the live map + picker)  ·  **Size:** S  ·
**Theme:** [vision §1](../vision/README.md) — the command view / the army's hierarchy

#### Why

ARM-55 gave hq the roll-up; it was only reachable by curl. The général surveys from the
console: following a live run, they should see its *shape* — where the activity landed, what
kind — beside the map, without scrolling the event stream.

#### What

- `useHqSummary(url, runId, …)` polls `GET /v1/runs/{id}/summary` (fetcher injectable, like
  `useHqRuns`); `RunSummary` mirrors hq's type.
- `RunRollup` renders the roll-up: **« Vue du général — récapitulatif »**, the events as
  labelled bars `Par type` and `Par machine`, each sorted most-frequent first, widths relative
  to the busiest. When hq is unreachable it stays quiet (renders nothing).
- `LiveMap` shows it beside the live map while a run is followed (summary fetcher is a test
  seam, like the runs fetcher).

#### Behaviour

- Following a brute-force run → `Par type` auth_fail dominates, auth_ok/treasure_read one each;
  `Par machine` ws2 dominates — the hammered host and the breach read instantly.

#### Acceptance

- A component test (injected fetcher) asserts the bars, their counts, the most-frequent-first
  order, and the full-width busiest bar; an unreachable hq renders nothing. `vitest`, `eslint`,
  `tsc` clean.
- Real proof: hq run locally, the console (with `NEXT_PUBLIC_HQ_URL`) following the run shows
  the roll-up live.

#### Scope / not yet

- No ADR — extends the hq live-stream epic (ADR-025) and the console.
- A *fleet* view across many runs at once (the général over the whole battlefield) is the next
  step, once more than one run is streamed at a time.
