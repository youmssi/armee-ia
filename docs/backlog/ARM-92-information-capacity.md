### ARM-92 — information capacity: how much the implant carries through a blackout (Arc C, step 2)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-91 (the autonomous implant, the cut/release loop), ADR-028  ·
**Size:** S  ·  **Theme:** the second unit measure of ARM-76, on the implant

#### Why

ARM-76's third unit measure: how much a unit stores and carries. Autonomy (ARM-91) showed the
implant keeps *working* while cut off; this shows how much that work is worth. Cut off from
command, the implant cannot send what it gathers, so it stores it on the foothold and carries
it out the moment the link returns — store-and-forward, the ground Arc D's fusion builds on
(ARM-77).

#### What

- **lab/real/attacker/foothold_agent.py** — each recon records its `haul`; while cut off the
  implant holds the haul, and on reconnection it emits a `carry` with the total it brought out.
- **bench/capacity.py** — the measure, pure: `capacity = records carried out across the
  blackout`; None when the link never dropped. Graded `scaled` (saturating, 0.5 at the budget),
  like the tarpit's hold. Surfaced by `bench capacity`, the attacker-side twin of order
  reactivity, as autonomy is.
- One real capture feeds both measures: no new scenario, no new run path — `RR7-autonomy`
  already cuts and restores the link, and the extended journal now carries the haul.

#### Behaviour (the committed real capture, vanguard, seed 1)

Cut off for four cycles, the implant gathered 21 records each cycle and could send none; when
the général released the foothold it carried all **84** out at cycle 8. Nothing was dropped, so
capacity equals the haul gathered. `bench capacity` → `84 enregistrements emportés … capacité
0,63` (budget 50).

#### Acceptance

- [x] Red-first: capacity is what it carried out; an implant stopped before the link returned
  carries nothing (capacity 0); a link that never dropped leaves capacity untested; graded on
  magnitude (`tests/test_capacity.py`).
- [x] Grounded: the measure recomputed from the committed real capture carries its whole haul.
- [x] `ruff check` + `ruff format --check` + `pytest` clean.

#### Scope / not yet

- A **store limit** (the implant forced to drop part of its haul when its hold is full) would
  make capacity bite rather than always equal the haul — a follow-up.
- Fusing two units' hauls into one picture is Arc D (ARM-77).
