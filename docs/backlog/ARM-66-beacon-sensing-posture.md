### ARM-66 — the sentinel earns a seventh posture: beacon sensing

**Type:** feat  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-11 (patrol/beacon), ARM-49 (robustness), ARM-63 (breadth coverage), ARM-64 (real breadth), ADR-014, ADR-026  ·  **Size:** M  ·
**Theme:** [vision §2](../vision/README.md) — élargir l'armée: a new posture re-opens headroom and grades a new tier

#### Why

The army's `sentinel` tier runs the patrol (ARM-11), which hears a foothold call home to an
off-map destination — but that signal was never scored on its own. It only made isolation
earlier, so the robustness table had no column for it and the sentinel tier was absent from
the grades entirely. The one posture that distinguishes the sentinel from the vanguard was
invisible.

#### What

- **bench/metrics.py** a new measure, `beacon_detected`: a true-positive detection under the
  defender's `c2_beacon` rule (ADR-014), mirroring `deception_detected` for the decoy.
- **bench/defense_catalogue.yaml** a seventh posture, `D-CIEL` (beacon sensing), graded
  `ratio` on `beacon_detected`.
- **bench/scenarios-real.yaml** `RRC-caldera-pivot` declares `beacon_detected` eligible — the
  only real scenario with an off-map call home (the sandcat agent; realkit forbids off-map
  egress to every other adversary, so Caldera is the honest beacon source).
- **episodes/** the `sentinel` tier captured on the real Docker lab (`RR4-decoy`, `RR5-tarpit`,
  `RRC-caldera-pivot`) and `vanguard`'s Caldera run re-captured so it records the beacon it
  faced without a patrol. **bench/competency.snapshot.json** regenerated.

#### Behaviour (proven visually on the real lab)

Only the sentinel runs the patrol, so it alone hears the beacon:

| tier | ciel | couverture | robustesse |
| --- | --- | --- | --- |
| none | — | 0.00 | 0.00 |
| reference | — | 0.65 | 0.78 |
| vanguard | 0.00 | 0.79 | 0.88 |
| sentinel | 1.00 | 0.93 | 0.96 |

`sentinel 1.0` (heard) sits beside `vanguard 0.0` (faced the same beacon, no patrol, missed
it) and `reference —` (never ran the Caldera track). The catalogue grew from six postures to
seven, so no tier below the sentinel saturates — headroom re-opens for everyone (ADR-026).

#### Acceptance

- Red-first: `tests/test_bench.py::test_beacon_detected_only_for_a_true_positive_patrol_signal`
  (a c2_beacon detection on the attacker → 1.0; on a legitimate source → 0.0), and
  `test_console_data.py::test_the_sentinel_alone_fields_the_whole_catalogue_including_beacon_sensing`
  (sentinel covers all seven; vanguard all but D-CIEL; coverage and robustness rise
  none < reference < vanguard < sentinel).
- `ruff check`, `ruff format --check`, `pytest` 196 clean. Snapshot drift guard passes.
- `console` lint + test (`vitest` 46) + build clean; the Ciel row and the sentinel column
  render from the snapshot (screenshotted).
- Real proof: the three sentinel episodes and the re-captured vanguard Caldera episode built
  on the real Docker lab (guard + patrol + workstation images, pinned Caldera), snapshot
  regenerated from them.

#### Scope / not yet

- Amends ADR-014 (beacon becomes a scored posture) and ADR-026 (seventh posture); no new ADR.
- `beacon_detected` is binary today (the patrol sensed the channel or it did not). Cadence or
  dwell-time grading (how early, how many hops) would be a `scaled` posture (cf. ARM-65) — a
  separate story, and the boundary ADR-014 already flags.
