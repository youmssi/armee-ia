### ARM-79 — spy or soldier: name the implant archetype from its footprint (Arc A, step 3)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-78 (the passive spy), ARM-66 (beacon sensing), ADR-028  ·  **Size:** S  ·
**Theme:** close Arc A — the *éclaireur* vs *soldat* distinction, named and surfaced

#### Why

Arc A asked the army to tell two intruders apart: the *éclaireur* (passive — lands and only
listens, ARM-78) and the *soldat* (active — moves laterally to the objective, the real pivot RR3).
Both already run on the lab; what was missing is naming which kind each capture faced. This closes
the arc not with a redundant attack but with the distinction itself, read from the evidence.

#### What

- **bench/implant.py** — `archetype(groundtruth)`: a pure classifier read from the attacker's own
  footprint. A `lateral_movement`/`objective` step → **soldat**; a `command_and_control` step with
  no lateral move → **éclaireur**; anything else (guessing, a recon sweep) → no implant. The ground
  truth is the attacker's record of what it *attempted*, so the archetype is a property of the
  attack, the same whatever the defence does with it — a soldier cut down before it pivots was still
  a soldier.
- **console/src/lib/episode.ts** — `implantArchetype`, the TypeScript twin, and an **Intrus** column
  on the runs table that badges each capture *soldat* / *éclaireur* / — (console surface).

#### Behaviour (the real captures)

`RR3-pivot` → soldat; `RR6-spy` → éclaireur (at every tier — it is read from intent, not outcome);
`RR2`/`RR4`/`RR5` (guessing, decoy sweep, tarpit) → no implant. The classifier also names the
synthetic pivots (`R3-pivot`, `R3b-adaptive`, `V2-valid-accounts` → soldat), so the badge is
consistent across both terrains.

#### Acceptance

- Red-first: soldat for a lateral footprint, éclaireur for a call-home-only footprint, None for a
  guesser (`tests/test_implant.py`); the console twin badges the three cases (`RunsList.test.tsx`).
- `ruff check` + `ruff format --check` + `pytest` (214) clean; console `eslint` + `vitest` (48) +
  `build` clean; visual proof on the runs table's Intrus column.

#### Scope / not yet

- The **Caldera** operation (`RRC`) is left unclassified: its report is reduced without the beacon
  or the pivot as attack-step phases, so the footprint is absent. Enriching that reduction to record
  them is a follow-up; until then the badge is omitted rather than guessed.
- Surfacing the archetype in the live **hq** fleet view (it needs the archetype in the Go
  `RunSummary`) — a follow-up.
- No new attack, no new network; nothing leaves the lab.
