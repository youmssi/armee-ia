### ARM-78 — the passive spy: an implant that listens, not one that moves (Arc A, step 2)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-74 (the named liaison), ARM-66 (beacon sensing), ADR-028, ADR-014  ·  **Size:** M  ·
**Theme:** the implant across a liaison — the *éclaireur* archetype, captured on the real lab

#### Why

Arc A (ADR-028) asked for the implant dropped on device B, in two archetypes: the *spy* (passive,
listens, minimal footprint) and the *soldier* (active, moves laterally). This story is the spy. Its
lesson is the one the owner reached for — "espion ou soldat ?" — made measurable: a quiet intruder
that steals nothing is **invisible to every outcome the army watches** except one.

Grounded first: the real sentinel capture already shows an implant beaconing (`ws2 → 10.66.2.2`),
and the patrol already hears it. The spy isolates that single signal from the noise of a loud
pivot — it lands with a handed credential and does nothing but call home.

#### What

- **lab/real/attacker/spy.py** — a real-terrain implant: it is handed a working account
  (`leak: weak_account`, a phished credential), logs in once over real ssh (a single `Accepted`
  line, no guessing), opens a held TCP connection from the foothold to an **off-map in-lab
  address**, and steals nothing — no loot, no pivot, no treasure touch. The one signal it leaves is
  the call home.
- **lab/shared/topology.py** — `off_map_address(zone)`: an address inside a zone's subnet that no
  host holds, derived from the topology (never a literal), so the beacon destination is off the
  service map yet inside the lab network. No packet leaves.
- **bench/scenarios-real.yaml** — `RR6-spy`, measured by `[detected, false_alert_rate,
  beacon_detected, treasure_intact]`.

#### Behaviour (real captures, four tiers, seed 4242)

| tier | detected | beacon_detected | treasure_intact |
|------|----------|-----------------|-----------------|
| none / reference / vanguard | 0 | 0 | **1** |
| sentinel | **1** | **1** | **1** |

The spy is caught **only** by the sentinel's patrol. Every lesser tier reads `treasure_intact = 1`
and `detected = 0` — "all is well" — while the intruder sits inside, listening. The trap is that the
treasure reads intact at *every* tier: an untouched treasure is not an absent intruder. Only the
beacon betrays the spy, and only a patrol hears it.

#### Effect on the scoreboard (worst-case, ARM-68/70)

The silent spy is a new, recruit-level ground that only the sentinel passes. It costs the
patrol-less tiers **two** postures at worst case:

- **Ciel** (beacon sensing, D-CIEL): a structural gap — no patrol, never demonstrated.
- **Guet** (detection, D-ALERTE): a *defeat*, not a gap — the tier detects elsewhere, but a quiet
  valid-account intruder evades it entirely, and a recruit-level defeat is not forgiven.

So the sentinel/vanguard gap widens (robustness 0.97 vs 0.80, coverage 0.94 vs 0.66): a tier that
looked near-complete is shown blind to the patient intruder. No new posture was needed — the spy
earns its lesson on the capabilities the catalogue already names.

#### Acceptance

- Red-first: the spy's trap invariant — beacon-only intrusion is caught only by the beacon rule, and
  the treasure reads intact whether it was caught or not (`tests/test_bench.py`).
- Four real captures (none/reference/vanguard/sentinel) show `detected`/`beacon_detected` 0 at every
  tier but sentinel, `treasure_intact` 1 everywhere; snapshot regenerated; console rebuilt.
- `ruff check` + `ruff format --check` + `pytest` (210) clean; console `eslint` + `vitest` (47) +
  `build` clean; visual proof on the console's per-tier board.

#### Scope / not yet (rest of Arc A)

- The **soldier** (*soldat*): the active implant that moves laterally across the liaison, louder and
  caught by containment rather than the patrol — a follow-up story (ARM-79).
- Surfacing the implant archetype on the console / hq map — a follow-up.
- No new off-map network; nothing leaves the lab.
