### ARM-17 — The console app (Next.js): the terrain map as a live React view

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-16 (merged)  ·  **Size:** M

#### Why

ADR-019 gave us a static terrain map generated from the topology. The vision wants the attack and
the defence unfolding over that map in real time, and eventually a surface people use. That needs a
real front-end. This story stands up that app and ports the map into it, as the foundation for the
replay and live views to come.

#### Decision

A Next.js app (App Router) in `console/`, React + TypeScript + Tailwind v4
([ADR-020](../adr/020-console-app.md)). The map's layout is a pure module tested without a browser;
the page reads and validates the lab's `topology.json` server-side (the one source of truth) and
renders the map. The generated static snapshot (`python -m bench view`) stays for CI/README.

#### Behaviour

- `npm run dev` serves the console; the home page is the terrain map.
- The map shows every zone and host from the topology, each host coloured by role, the attacker
  marked distinctly, faint links between hosts that share a zone, and the army sidecars each host
  carries — rendered from `topology.json`, so it never drifts.
- The app builds and renders without reaching the network (system fonts, no web-font fetch).

#### Acceptance

- A failing test first: there is no `TerrainMap` to render.
- `src/lib/terrain.ts` is pure and `src/components/TerrainMap.tsx` is tested with Vitest: every
  zone and host present, the attacker marked, the sidecars annotated, and no external URL emitted.
- `npm run lint`, `npm run test` and `npm run build` are green; a `console` CI job runs them.
- Visual check: the rendered page shows the galaxy map — three zones, the nodes by role, the
  sidecar rings, the legend — matching the generated snapshot.

#### Next

- ARM-18: load a finished run as an *episode* (events, decisions, ground truth) and list runs.
- ARM-19: a playback timeline — scrub a run and watch the map light up (compromised, isolated,
  detained), the attacker's path advancing.
