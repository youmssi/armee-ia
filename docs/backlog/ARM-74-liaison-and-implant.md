### ARM-74 — the liaison between two devices, and the implant

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-58 (adaptive adversary on the lab), ADR-028  ·  **Size:** L (arc, 2–3 stories)  ·
**Theme:** lateral movement made concrete — the attacker/defender duel on a real pivot

#### Why

The lab already pivots (the Caldera `RRC` scenario, an AI adversary), but the move is opaque: there
is no explicit model of the **liaison** between two devices, nor of the **implant** left on the far
side. The owner wants to see how one reaches device B from device A, and what the dropped agent is.

#### What (arc)

1. **The liaison** — a first-class edge of the lab graph: `Link{from, to, protocol, reachable}`,
   derived from the compose mesh. Pivoting = traversing an edge after gaining the means (stolen
   credentials or an exploit on the link).
2. **The implant** — a small agent dropped on B that opens a **beacon to an in-lab C2** (no off-map
   egress). It is captured on the real lab and is **detected by patrol / cut by the guard** — the
   capability exists to exercise the blue detections, nothing more.
3. **Spy vs soldier** — two archetypes with distinct detection profiles: the *éclaireur* (passive,
   minimal footprint, quiet beacon) and the *soldat* (active, lateral, louder). Each becomes a
   graded posture with its own training ground.

#### Acceptance

- Red-first: a real capture where the implant beacons from B and patrol names it; the guard cuts the
  liaison edge; the two archetypes read distinct detection scores.
- Grounded: captured on the lab, no fabricated events, nothing leaves the lab. Visual proof (hq live
  + console).
- Lead story ADR for the posture definitions; `cargo` + `ruff` + `pytest` + console gates green.

#### Scope / not yet

- No new off-map network. The confidence/fusion of what the implant hears is Arc D (ARM-77).
