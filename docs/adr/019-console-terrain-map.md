# ADR-019: The console starts as a standalone terrain map rendered from the topology

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-16

## Context

The owner's vision (docs/vision) asks to *see* the system: a map of nodes, like points in a
galaxy — every machine, the army's agents on them, and what links them — and later the attack
and the defence unfolding over it in real time. The full web console with a documentation
site and clients is planned for phase 6 (ADR-007). But the value of seeing the terrain is
worth having now, long before that stack exists, and it needs no server: everything the map
shows already lives in the topology, the one source of truth.

## Options considered

1. **A standalone HTML map generated from the topology (chosen).** A pure function renders
   the parsed topology into a single self-contained HTML file — inline SVG and CSS, no
   external fetch — exposed as `bench view`. It is tested without a browser, versioned in the
   repo, and opens anywhere with nothing reachable, exactly like the lab. It is deliberately
   the seed of the phase-6 console, not that console: a later story drives the same map with a
   run's events so the attack and defence light up over it.
2. **Start the phase-6 web stack now (Fumadocs/clients, ADR-007).** The real destination, but
   a large build with its own toolchain and hosting, out of order and far heavier than seeing
   the terrain needs today. Deferred to its phase.
3. **A map built on an external JS graph library (d3, cytoscape, …).** Richer out of the box,
   but it pulls a dependency and an external fetch into an artifact whose whole point is that
   it opens sealed, and it couples the first console piece to a library choice better made
   when the phase-6 console is designed. Rejected for now; revisit in phase 6.

## Decision

Option 1. A new pure module `bench/console.py` exposes `render_map(topology) -> str`, and
`python -m bench view --out <file>` writes the HTML. The map lays the zones out left to right
along the attacker's path (DMZ → office → vault), places each host in its home zone coloured
by role (the attacker red, the treasure gold, the decoy violet, …), draws a faint link
between every pair of hosts that share a zone (red when the attacker is one end), annotates
each host with the army sidecars its role carries (guard/patrol/tarpit) and shows the
reference defender as the command node over all. It is rendered from `topology.json` alone, so
it never drifts from the terrain the bench actually runs.

## Consequences

- **The value of seeing the system arrives now**, on the data we already have, with no server
  and no new dependency.
- **It cannot drift from the terrain**: one source (the topology) feeds the lab, the compose
  files and the map alike. A new host or zone appears on the map for free.
- **Forward-compatible.** Nodes carry stable `data-host` / `data-role` / `data-sidecars`
  attributes, so the next story can drive state (compromised, isolated, detained) over the
  same map from a run's events, which is the "attack unfolding in real time" the vision asks
  for.
- **Sealed, like the lab.** No external fetch, so the map opens with nothing reachable.
- **Not the phase-6 console.** This is its seed; the full web console, clients and docs site
  remain ADR-007's scope. The generated map is a tool, versioned beside the bench.
