### ARM-81 — the général's approval desk: the autonomy gate made visible (Arc B)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-75 (the autonomy gate), ADR-029  ·  **Size:** S  ·
**Theme:** human-on-the-loop command — show what the engine owns and what waits for the human

#### Why

ARM-75 built the gate (order levels, an autonomy threshold, human approval the AI can never give
itself). The owner asked to **see** it — the console first (vision §1: "voir son système"). The
desk makes the governance split tangible: at a glance, what the army did on its own, and what is
waiting for the général.

#### What

- **`bench/command_board.py`** — `command_board(episodes, playbook)`: reads what actually happened
  on the terrain and turns each defensive response into a command proposal at an order level, then
  routes it through the gate. A beacon or an early isolation is a `CONTAIN` on autopilot; an attack
  that got through proposes a `MANEUVER` (isolate the zone); a promoted playbook tactic proposes a
  `DOCTRINE` change. Autopilot runs; escalations wait. Pure, deduplicated, tested with no lab.
- Wired into the console snapshot (`bench/console_data.py`, guarded against drift).
- **`console/src/components/ApprovalDesk.tsx`** — two columns, "sur pilote automatique" vs "en
  attente du général", each proposal an order-level badge + action + its grounding, with the
  autonomy threshold named. Rendered at SSR from the snapshot, so the console never drifts.

#### Behaviour (from the real captures)

Autopilot: the containment on R1-scan's early isolation and on RR6-spy's beacon. Awaiting the
général: the zone manoeuvre on R3-pivot (the intruder got through) and the doctrine entry for the
promoted "Brute Force" tactic.

#### Acceptance

- Red-first: the board routes a beacon to autopilot, a succeeded attack to an awaiting manoeuvre, a
  promoted tactic to an awaiting doctrine change (`tests/test_command_board.py`); the console splits
  autopilot from awaiting (`ApprovalDesk.test.tsx`).
- `ruff check` + `ruff format --check` + `pytest` clean; console `eslint` + `vitest` + `build`
  clean; visual proof on the desk.

#### Scope / not yet

- The desk **renders** the gate (review). Interactive approve/reject and a threshold slider need a
  backend — they come with the **hq** wiring (the after-action report per decision).
- No new attack, no new network; nothing leaves the lab.
