### ARM-36 — Replay an episode on the live map

**Type:** feature  ·  **Repos:** armee-ia (console)  ·
**Dependencies:** ARM-35 (interactive panels), the Replay component  ·  **Size:** S

#### Why

The home page carried a standing promise under the runs list — *"Bientôt : ouvrir un épisode et le
rejouer sur la carte."* The replay already existed on each run's own page; the top map stayed static.
This keeps the promise: the galaxy map itself replays a chosen episode in place.

#### What

`LiveMap.tsx` wraps the home map: a run picker (`select`) sits above the terrain. At rest it renders
the static `TerrainMap`; pick a run and it swaps to the full `Replay` for that episode — the same
controls, host-state overlay and event log as the detail page, now on the home galaxy. "retour à la
carte" returns it to rest. The per-run detail page (`/runs/[id]`) and the runs list are unchanged.

#### Behaviour

- Selecting `RRC-caldera-pivot · vanguard · réel` replays the real Caldera containment run on the
  map: `ws2` takes the containment ring, the attacker fans across hosts, the log streams.
- The resting map shows no replay controls; returning clears them.

#### Acceptance

- vitest covers the resting state (static map, no controls), the swap to replay on selection, and the
  return to rest. Console typecheck / lint / vitest (23) and `next build` green.

#### Next

- Speed controls on the timeline; let the elite (ARM-34) propose from the console.
