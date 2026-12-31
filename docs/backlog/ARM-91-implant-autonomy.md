### ARM-91 — the autonomous implant under intermittent command (Arc C, attack side, step 1)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-87 (order reactivity), ARM-88 (release orders), ARM-78 (the implant), ADR-028, ADR-031  ·
**Size:** M  ·  **Theme:** a unit that keeps operating when its command link drops

#### Why

ARM-76 asked to measure autonomy under intermittent signal: can a unit keep acting when the C2
link drops, without being caught. The owner chose the attack side, and chose the général's own
order loop as the cut: the général quarantines the foothold (ARM-87) and later releases it
(ARM-88). While it is cut off an autonomous implant should keep working; a tethered one goes
dormant, waiting for orders that never come.

#### What

- **lab/real/attacker/foothold_agent.py** — the implant runs *on* the foothold, launched
  detached, so it outlives the operator's ssh tether and the général's quarantine. Each cycle
  it checks whether it still reaches a live in-lab host (its sign of contact) and does the local
  reconnaissance it can with no network — it reads what the foothold already holds. stdlib only.
- **lab/real/attacker/autonomous.py** — the driver: lands with a handed credential, plants the
  agent and launches it, then lets go. The cut, the wait and the collection are the bench's,
  because the operator cannot reach a quarantined foothold.
- **bench/autonomy.py** — the measure, pure: `autonomy = offline cycles it kept working /
  offline cycles it lived through`. None (shown "—") when the link never dropped. Surfaced by
  `bench autonomy`, the attacker-side twin of order reactivity (ARM-87), not on the scoreboard.
- **bench/run.py** — `driver: autonomy`: plant, then drive the général's cut and release off the
  implant's own journal (reachable over `docker exec` even while the host is quarantined), so
  the capture is deterministic however fast the guards start.
- **bench/scenarios-real.yaml** — `RR7-autonomy`. The cut needs a guard on the foothold, so it
  runs at vanguard or sentinel.

#### Behaviour (real capture, vanguard, seed 1)

The général quarantines `ws2` for four cycles and releases it. The implant's journal
(`captures/real-vanguard-RR7-autonomy.jsonl`): cycles 1–3 in contact, 4–7 cut off (the
reference probe times out), 8 back in contact. It completed its local recon in all four offline
cycles, so **autonomy is 1.0**. The outcomes stay quiet — a cut-off implant reading local files
touches no treasure and the defender sees nothing (detected 0, treasure_intact 1).

#### Acceptance

- [x] Red-first: an implant that keeps working through the blackout is fully autonomous; one
  that goes dormant scores 0; a link that never dropped leaves autonomy untested
  (`tests/test_autonomy.py`).
- [x] Grounded: the measure recomputed from a committed real capture scores 1.0.
- [x] `ruff check` + `ruff format --check` + `pytest` clean.

#### Scope / not yet

- The **tethered** implant as a captured contrast (it goes dormant when cut off): the agent
  already carries the `--tethered` behaviour; capturing it is a follow-up.
- **information capacity** (how much the implant stores and carries) — the next ARM-76 measure.
- Surfacing autonomy on the console / hq — a follow-up, as the spy and soldier were.
