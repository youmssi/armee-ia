### ARM-42 — Animate the attacker's path on the replay

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-36 (replay on the live map)  ·  **Size:** S

#### Why

The replay painted hosts (compromised / isolated / alerted) and faint static links, but the eye had to
guess which host the attacker was touching at each moment. A single animated beam to the current target
makes the attacker's path legible as it unfolds.

#### What

- `TerrainMap` accepts an optional `overlay.path = { from, to }` and draws an animated beam between the
  two resolved host positions — a glowing base line plus a flowing dashed line (marching ants). No beam
  when an endpoint is unknown.
- `Replay` computes the current move from the last event: `from` = the host the event's `src` resolves
  to, `to` = the event's `target_host` if set, else the host the event landed on. It skips the
  defender's own reactions (detection / isolation) and self-loops, so the beam only ever shows an
  attacker move.
- CSS: `beam-flow` (dash offset) and `beam-pulse` (glow), both disabled under
  `prefers-reduced-motion`.

#### Behaviour

- Scrubbing a replay, the beam tracks from the attacker (or its current foothold) to the host it is
  probing / pivoting to, and disappears on purely defensive moments.

#### Acceptance

- Console: `TerrainMap` tests (beam between two known hosts; no beam when an endpoint is unknown).
  Console (29) and Python gates green; `next build` green.

#### Next

- The `hq` live stream into the console (replace the committed snapshot/episodes with a live feed).
