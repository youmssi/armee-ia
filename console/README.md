# Console

The web console for Armée IA — the live view of the terrain. It starts as a read-only map
(zones, machines, and the army's agents on them) and grows into the real-time view of an attack
and the defence unfolding over it.

Next.js (App Router) + React + TypeScript + Tailwind v4. The map is rendered from the lab's
`topology.json` — the one source of truth, read server-side — so it never drifts from the terrain
the bench runs. Decision and alternatives: [ADR-020](../docs/adr/020-console-app.md).

## Develop

```bash
npm install
npm run dev          # http://localhost:3000
npm run test         # Vitest — pure render tests, no browser
npm run lint
npm run build        # production build (also type-checks)
```

The terrain map's layout (`src/lib/terrain.ts`) is a pure module, tested without a browser. The
same model backs the generated static snapshot (`python -m bench view`).

## What it does

- The terrain map, rendered from the topology.
- The runs captured by the bench (`python -m bench episode`), listed with their outcome.
- Open a run and replay it on the map: play or scrub a timeline and watch hosts turn compromised,
  contained and alerted, an animated beam tracking the attacker to the host it is touching, with the
  event log and the outcome. Pick a run straight from the home map to replay it there in place, or
  open it on its own page for the detail.
- Follow a run **live** off hq (ADR-025): set `NEXT_PUBLIC_HQ_URL` to an hq base URL and the home
  map shows a "Runs en direct (hq)" picker listing the runs hq is executing (polled from
  `GET /v1/runs`, with a running/done badge and live event count). Pick one and the map is driven by
  hq's event stream (`EventSource`) instead of a captured file. Unset, the console stays fully static
  (replay only), so the committed snapshot and episodes remain the offline view. Beside the live map,
  the **général's command view** rolls the followed run up by event type and by host (from
  `GET /v1/runs/{id}/summary`), so the shape of a run reads at a glance. Once the run has
  finished it leads with a **verdict** — treasure held, intruder seen, move contained — read
  from the run's outcome measures. Above the map, a
  **fleet roll-up** (from `GET /v1/summary`) surveys the whole battlefield: how many runs, how
  many live, total events, the runs by scenario and by defense, and a **verdict** row tallying
  the finished runs' outcomes (treasure held, intruder seen, move contained) as held/total.
- The army's competence, from the snapshot the bench writes (`python -m bench console-data`): the
  catalogue of methods (which are graduated), the ranks and what each masters, and an assault
  showing how the hierarchy covers an objective — escalating the hard methods to the elite. Filter
  it by layer to scope both the attacker catalogue and the defensive postures at once, and open a
  method's training ground to jump to the captured run that proves it. A "Comment l'armée découvre"
  panel shows the three proposers of the exploration engine: the deterministic parameter and plan
  searches with their promoted discoveries, and the elite's reasoning tier run via `bench elite`. An
  "L'auto-amélioration" panel shows a unit closing its gap — its starting gap, the validated chain it
  trains, and whether it can now mount the assault itself.

## Where it is going

- A smoother attacker-path animation; the elite's reasoning (proposers) surfaced in the console.
- When the headquarters (`hq`) streams live, the same app binds to that stream.
- Types from the project's protobuf contracts; a validation boundary only where input is
  untrusted.
