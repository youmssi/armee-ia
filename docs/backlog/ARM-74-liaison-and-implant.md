### ARM-74 — the liaison between two devices (Arc A, step 1)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-58 (adaptive adversary on the lab), ADR-028  ·  **Size:** S  ·
**Theme:** lateral movement made concrete — name the bridge the pivot rides, from the real terrain

#### Why

Arc A (ADR-028) makes lateral movement explicit. Today the pivot reaches the treasure through an
*implicit* bridge: `ws2` is dual-homed across the office and the vault, so a foothold on it can relay
across the perimeter — but nothing names that. The owner asked "le pont, c'est quoi ?" This first
step answers it from the real topology, before any implant is modelled.

#### What

- **lab/shared/topology.py** — `is_bridge`, `zones_of`, `zones_of_role`, and `treasure_liaisons`:
  the dual-homed hosts that hold an address in the treasure's zone AND an outer one, so a foothold on
  one can relay across the perimeter. Pure, stdlib, shared by lab and bench.
- **bench liaisons** — a command that renders the liaisons into the treasure and names the one the
  pivot rides. Derived from the committed topology, so the bridge the attack crosses is a bridge the
  terrain actually has.

#### Behaviour (real topology)

Three liaisons into the vault where `db` sits: `web` (dmz→vault), `ws2` (office→vault), and `users`
(the legitimate user — a structural bridge, benign: who *can* cross, not who intends to). `ws1` is
office-only and bridges nothing; the treasure host itself is the far end, never a liaison. The pivot
takes its foothold on `ws2` — a real bridge.

#### Acceptance

- Red-first: `ws2`/`web`/`users` are the treasure liaisons, `ws1` and `db` are not, and the pivot's
  `foothold` is among them (`tests/test_topology.py`).
- `ruff check` + `ruff format --check` + `pytest` (209) clean; `bench liaisons` renders the bridges
  (visual proof).

#### Scope / not yet (rest of Arc A)

- The **implant** dropped across a liaison onto device B (spy vs soldier, distinct detection
  profiles), captured on the real lab and cut by the guard — a follow-up story (ARM-78).
- Surfacing the liaison in the console / hq map — a follow-up.
- No new off-map network; nothing leaves the lab.
