### ARM-16 — The console, part 1: a live map of the terrain

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-2 (merged)  ·  **Size:** S

#### Why

The owner's vision (docs/vision) asks to *see* the system: a map of nodes, like points in a
galaxy — every machine, the army's agents on them, and what links them. The full web console
is phase 6, but the value of seeing the terrain is worth having now, on the data we already
have, with no server.

#### Decision

The console starts as a standalone terrain map rendered from the topology
([ADR-019](../adr/019-console-terrain-map.md)): a pure `render_map(topology)` and
`python -m bench view` that writes a single self-contained HTML file — inline SVG and CSS, no
external fetch — laying out the zones along the attacker's path, each host coloured by role,
faint links between hosts that share a zone, the army's sidecars annotated per host, and the
defender as the command node. It is the seed of the phase-6 console, not that console: a later
story drives the same map with a run's events.

#### Behaviour

- `python -m bench view --out reports/terrain.html` writes the map.
- Every zone and host from the topology appears; the attacker is marked distinctly; each host
  shows the sidecars its role carries (guard/patrol/tarpit).
- The file opens with nothing reachable (sealed, like the lab).

#### Acceptance

- A failing test first: there is no console to render the map.
- `render_map` is pure and tested without a browser: every host and zone present, roles and
  sidecars marked, no external URL in the output.
- `ruff` clean, `pytest` green.
- Visual check: the rendered map shows the three zones, the eight nodes by role and the
  sidecar rings.
