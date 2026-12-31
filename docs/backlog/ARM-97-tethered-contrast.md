### ARM-97 — the tethered implant, captured as a contrast (Arc C polish)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-91 (autonomy), ARM-92 (capacity)  ·  **Size:** XS  ·
**Theme:** make the autonomy lesson legible by its opposite

#### Why

ARM-91 measured autonomy on an implant that keeps working while cut off; the measure only bites if
its opposite is shown. A *tethered* implant does its recon only while in contact, so when the
général cuts it off it goes dormant — autonomy 0, capacity 0. The agent already carried the
`--tethered` behaviour; this captures it, the way the spy and the soldier were paired.

#### What

- **lab/real/attacker/autonomous.py**, **bench/run.py** — a `tethered` scenario flag passes
  `--tethered` to the on-host agent.
- **bench/scenarios-real.yaml** — `RR7b-tethered`, the same cut and release as RR7-autonomy.
- **captures/real-vanguard-RR7b-tethered.jsonl** — the committed capture.

#### Behaviour (the committed real capture, vanguard, seed 1)

Cut off cycles 4–7, the tethered implant did no recon: `bench autonomy` → `actif 0/4 cycles coupé
— autonomie 0,00`; `bench capacity` → `0 enregistrements emportés — capacité 0,00`. The autonomous
capture, on the same terrain, scored 1,00 and carried 84 records.

#### Acceptance

- [x] Grounded: the committed tethered capture scores autonomy 0 and capacity 0, against the
  autonomous capture's 1,0 and full haul (`tests/test_autonomy.py`, `tests/test_capacity.py`).
- [x] `ruff` + `pytest` clean.

#### Scope / not yet

- A store limit so capacity bites even for the autonomous implant, and a per-window fusion match,
  remain the open polish.
