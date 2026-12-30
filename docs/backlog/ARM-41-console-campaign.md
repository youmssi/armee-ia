### ARM-41 — Surface the self-improvement campaign in the console

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-28/40 (campaign), ARM-39 (console exploration)  ·  **Size:** S

#### Why

The console showed the catalogue, the discovery (ARM-39) and the assault, but not the loop that makes
the army *self-improving*: a unit that lacks a competency acquires it. Surfacing a campaign closes the
story — discover, measure, learn, until the unit covers the objective itself.

#### What

- `bench console-data` computes a `campaign` block: a `soldat` aiming for `T1213` runs the
  deterministic search-driven campaign on a fresh sheet seeded from its baseline, recording the gap
  before, the validated chain, what it trained, the gap after and whether it is covered. Deterministic
  and reproducible (the elite can also drive it live via `bench campaign --elite`), so the drift guard
  stays meaningful.
- The console renders an "L'auto-amélioration" panel: a three-step flow — starting gap → validated
  chain (with its source) → gap after — and the FERMÉ / ÉCART verdict.

#### Behaviour

- The soldier starts without the pivot/loot/exfil chain; the panel shows the gap, the validated chain
  `T1090.001 → T1552.001 → T1213`, "écart comblé", and "FERMÉ : soldat peut désormais mener l'assaut
  sur T1213 seul".

#### Acceptance

- Python: the snapshot carries the campaign (soldat, gap closed, source `search`); drift guard holds.
- Console: zod schema (`campaign` nullable, default `null` for old snapshots) + a component test.
  Python 175 and console (27) gates green; `next build` green.

#### Next

- A smoother attacker-path animation; the `hq` live stream into the console.
