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

## Where it is going

- Load a finished run as an *episode* (its events, decisions and ground truth) and replay it on
  the map — the attack and the defence lighting up over the nodes.
- When the headquarters (`hq`) streams live, the same app binds to that stream.
- Types from the project's protobuf contracts; a validation boundary only where input is
  untrusted.
