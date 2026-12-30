### ARM-45 — the console follows a run live off hq

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-43 (hq stream), ARM-44 (bench emitter)  ·  **Size:** M  ·
**Epic:** hq live stream

#### Why

hq streams run events and the bench feeds it; now the console *watches*. The live map
driven by hq's event stream is the payoff of the epic — a run unfolding on the
terrain as it happens, not a replay of a captured file.

#### What

- `lib/live.ts`: `useLiveRun(url, runId, factory)` opens an SSE connection (the
  `EventSource` behind an injectable factory, so it is tested without a browser),
  accumulates records, and tracks status (`connecting` → `live` → `ended` / `error`).
  `classify(records)` splits them back into telemetry events and `attack_step` ground
  truth, so the **same `stateAt` logic the replay uses** drives the live map.
- `LiveRun`: the terrain painted from the live stream — host status, the attacker
  beam, a live event log, and a status badge.
- `LiveMap` gains a "suivre en direct (hq)" toggle, shown only when `NEXT_PUBLIC_HQ_URL`
  is set and a run is chosen (its id is the episodeId, which matches the bench's run
  id). Without the env var the console is unchanged — fully static, replay only.
- hq ends a finished run's stream with a named `end` event (so `EventSource` closes
  instead of auto-reconnecting and replaying), and allows cross-origin reads (CORS).
- `emit` now streams the ground truth too, so the live view knows which hosts the
  attacker took, exactly as the replay does.

#### Behaviour

- With hq running and `bench emit` feeding a run, picking that run and choosing "suivre
  en direct" paints the map live: hosts turn compromised, the beam tracks the attacker,
  the log fills, and the badge reads "● en direct" then "terminé".

#### Acceptance

- `lib/live.test.ts` (classify + the hook over a fake source), `LiveRun.test.tsx` (map
  painted from streamed records), `LiveMap.test.tsx` (the toggle appears only with hq).
  Go stream test asserts the `end` event and CORS header. All gates green; `next build`
  stays static when `NEXT_PUBLIC_HQ_URL` is unset.
- Real proof: hq + `bench emit` + the console in live mode, the map driven by the SSE
  stream across origins (captured in the PR).

#### Next

- Persistence and the bus behind hq's routes; a live run picker fed by `GET /v1/runs`.
