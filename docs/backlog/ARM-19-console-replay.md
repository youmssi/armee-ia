### ARM-19 — Replay a run on the map: the attack and the defence unfolding

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-18 (merged)  ·  **Size:** M

#### Why

The heart of the vision: *see* the system defend itself — the attack and the defence unfolding
over the terrain in real time. ARM-18 captured runs as episodes; this opens one and replays it on
the map, with a timeline you can play and scrub.

#### Decision

Replay is a pure function of the episode ([ADR-020](../adr/020-console-app.md), replay first):
`stateAt(episode, topology, t)` returns, for a moment `t`, which hosts are compromised, which the
defender has contained, and which have just been alarmed — resolving each event's source IP to its
node. The `TerrainMap` gains an optional overlay that paints those states; a client `Replay`
component drives `t` with a play/pause loop and a scrubber, and shows the event log and the
outcome. No new backend: it reads the committed episodes.

#### Behaviour

- Each run in the list links to `/runs/<defense>-<scenario>`, which replays it.
- Play or scrub the timeline: hosts turn compromised (red ring) as the attacker takes them,
  contained (dimmed, dashed) as the defender isolates them, and alerted (pulse) when an alarm
  sounds; the event log and caption track the current moment.
- The outcome is shown plainly — *trésor compromis* vs *attaque tenue · détectée*.

#### Acceptance

- A failing test first: there is no `stateAt` and no replay overlay.
- `stateAt` / `eventsUpTo` are pure and unit-tested (compromise on successful foothold, containment
  and alarm resolving the attacker IP, a failed foothold not counted, the log through `t`).
- `TerrainMap`'s overlay is tested (a host reads its status). Lint, tests and build green.
- Visual check: the same scenario tells two stories — `none` ends with the treasure compromised,
  `reference` ends with the attacker contained and the attack held.

#### Next

- Speed controls and a smoother attacker-path animation; richer per-event captions.
- Real-terrain episodes (OpenSSH / PostgreSQL / nginx), captured the same way.
- When the headquarters (`hq`) streams, bind the same map to the live stream.
