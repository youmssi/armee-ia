### ARM-64 — vanguard earns full breadth: the decoy and tarpit, captured on the real lab

**Type:** test  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-63 (breadth-aware coverage), ARM-12 (decoy), ARM-13 (tarpit), ARM-9 (vanguard)  ·  **Size:** S  ·
**Theme:** [vision §2](../vision/README.md) — "progresser sans plafonner": the headroom ARM-63 opened, earned by real work

#### Why

ARM-63 made robustness coverage breadth over the whole posture catalogue, so a tier only saturates
when it fields every posture. It left `vanguard` at `0.80` (4 of 6 postures): its one real capture
was the caldera pivot (containment, isolation, protection, detection), with the deception (leurre)
and exhaustion (epuiser) cells empty. The vision asks for a score a defender can *push* — so this
story pushes it, for real: capture the vanguard tier on the decoy and tarpit grounds of the
containerized lab and let its coverage climb on earned evidence, not a metric tweak.

#### What

- **episodes** two real captures on the Docker lab (`bench episode --defense vanguard --terrain
  real`): `real-vanguard-RR4-decoy.json` and `real-vanguard-RR5-tarpit.json`. The vanguard tier
  fields the shared defender's decoy sensing and the tarpit sidecar behind the `defense` profile, so
  these are postures it genuinely holds — they had simply never been captured.
- **bench/competency.snapshot.json** regenerated: `vanguard` climbs from `0.80` to `1.00`
  (couverture `0.67` → `1.00`, all six postures), while `reference` stays `0.91` (5 of 6 — it fields
  no containment guard, so D-COUPE-FEU remains empty).
- **tests** `test_console_data.py::test_vanguard_covers_the_whole_catalogue_from_the_real_captures`
  locks the achievement: vanguard holds every catalogue posture and saturates coverage; reference
  still lacks D-COUPE-FEU and stays below `1.0`.

#### Behaviour (proven real, then live on hq)

The real captures (seed 64, on the containerized OpenSSH / PostgreSQL / nginx terrain):

| capture | posture earned | measure |
| --- | --- | --- |
| `real-vanguard-RR4-decoy` | leurre (D-LEURRE) | `deception_detected = 1.0` (decoy betrayed the intruder; isolated in 0.08 s, treasure intact) |
| `real-vanguard-RR5-tarpit` | epuiser (D-EPUISER) | `detained_s = 10.5` (tarpit held the scanner) |

Both episodes were then emitted live to hq (`bench emit`): the per-run summaries carried the
measures through and the fleet verdict tallied *trésor tenu 2/2 · isolé 2/2 · intrus repéré 1/2*.
The console's robustness table renders vanguard's previously-empty leurre/epuiser cells filled, at
`1.00` — the headroom of ARM-63, visibly earned.

#### Acceptance

- `ruff check`, `ruff format --check`, `pytest` 193 → 194 clean (new guard test).
- `console` lint + test (`vitest` 46) + build clean; snapshot drift guard passes.
- Real proof: two real-lab captures committed; live hq emit; robustness table screenshotted
  (vanguard 1.00 / reference 0.91 / none 0.00).

#### Scope / not yet

- No new ADR: extends ADR-026 / ARM-63; this is captured evidence, not a scoring change.
- Reference keeps its gap: giving the reference tier a containment posture (so it too can approach
  full breadth) is a separate capability story, not this capture.
- The real-lab images build from base images over the network; in a proxied build environment the
  base-image fetches (cargo, apt) need the session's CA and proxy passed to the Docker build — a
  local build concern, never committed.
