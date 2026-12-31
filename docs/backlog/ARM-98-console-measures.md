### ARM-98 — the implant's autonomy and capacity on the console (Arc C/D polish)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-91 (autonomy), ARM-92 (capacity), ARM-96 (the console fusion view)  ·
**Size:** XS  ·  **Theme:** the implant's whole story, visible in one place

#### Why

ARM-96 put hq's fused picture on the console, but the two implant measures it rests on — autonomy
and information capacity (ARM-91/92) — were only on the command line. This shows them beside the
fused picture, so the implant's story reads whole on the console.

#### What

- **bench/console_data.py** — the snapshot's `fusion` section gains `autonomy` and `capacity`
  (value, grade and counts), computed from the same committed capture.
- **console** — `FusionPicture` shows a line: autonomy (active cycles while cut off) and capacity
  (records carried). Zod schema extended; the test covers it. No new capture.

#### Behaviour (committed snapshot, host ws2)

"L'implant, coupé du commandement : Autonomie 100 % (actif 4/4 cycles coupé) · capacité 63 % (84
enregistrements emportés)."

#### Acceptance

- [x] The snapshot carries autonomy and capacity in the fusion section, regenerated and guarded by
  the drift test.
- [x] `FusionPicture` shows both, with a vitest assertion.
- [x] `ruff` + `pytest` (317); console `eslint` + `vitest` (61) + `build`.

#### Scope / not yet

- A store limit so capacity bites, a per-window fusion match, and a live hq surface remain the open
  polish.
