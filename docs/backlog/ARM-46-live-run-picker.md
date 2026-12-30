### ARM-46 — a live run picker fed by hq

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-45 (console live consumer)  ·  **Size:** S  ·
**Epic:** hq live stream

#### Why

Following a run live (ARM-45) was tied to a committed episode. But hq knows the runs
being executed *now* — including ones with no committed episode. A picker fed by
`GET /v1/runs` lets the operator follow any run hq is running, the moment it starts.

#### What

- `lib/live.ts`: `useHqRuns(url, { intervalMs, fetcher })` polls hq's run listing and
  returns the runs plus whether hq is reachable; the fetcher is injectable for tests.
- `LiveRuns`: the picker — a row per run (scenario · defense, a running/done badge, its
  event count), each followable; "hq hors ligne" when unreachable, an empty hint
  otherwise.
- `LiveMap` shows the picker when `NEXT_PUBLIC_HQ_URL` is set; choosing a run follows it
  live (the map driven by hq's stream), "quitter le direct" returns to the map. The
  captured-episode replay is unchanged, and the console stays fully static without the
  env var.
- The default `EventSource` factory is a no-op outside a browser (SSR / tests safe).

#### Behaviour

- With hq running and `bench emit` feeding runs, the picker lists them with live event
  counts and a running/done badge; picking one paints the map live.

#### Acceptance

- `LiveRuns.test.tsx` (lists + follows a run; hq-offline state over an injected fetcher)
  and an updated `LiveMap.test.tsx` (picker shown only with hq; follow then leave). All
  gates green; `next build` stays static when `NEXT_PUBLIC_HQ_URL` is unset.
- Real proof: two runs seeded into hq (one done, one still streaming) listed in the
  picker with their badges and counts (captured in the PR).

#### Next

- Persistence and the bus behind hq's routes, so run history survives restarts.
