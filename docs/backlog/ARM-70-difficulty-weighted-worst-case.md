### ARM-70 — a defeat on a harder adversary costs less

**Type:** refactor  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-68 (worst-case), ARM-63/66 (breadth), ADR-026  ·  **Size:** S  ·
**Theme:** [vision §2](../vision/README.md) — a fairer worst-case: judge a tier's record against how hard each fight was

#### Why

ARM-68's worst-case takes a tier's lowest showing across the grounds that test a posture. But not
all grounds are equal: being slow to isolate a sophisticated Caldera adversary is not the same
failure as being slow on a noisy recruit brute-force. A flat worst-case punishes both the same.

#### What

- **bench/defense.py** — the worst showing is weighted by ground difficulty. Each ground's gap
  `1 - proficiency` is scaled by `cost(level)` (`recruit` `1.0`, `veteran` `0.75`, elite / AI
  adversary `0.6`), so the same defeat costs less on a harder adversary; the worst of the adjusted
  showings is the proficiency. **Difficulty forgives a defeat, not an absence**: a posture a tier
  never demonstrated (best showing zero) is a structural gap, kept at its raw worst, so the breadth
  story stays honest.
- **bench/console_data.py** — the snapshot carries each run's `level` through to the grading.
- **bench/competency.snapshot.json** regenerated — no new capture.

#### Behaviour (committed real captures)

| tier | before (ARM-69) | after | what moved |
| --- | --- | --- | --- |
| none | 0.00 / 0.00 | 0.00 / 0.00 | — |
| reference | 0.21 / 0.34 | 0.23 / 0.38 | detection 0.00 → 0.25 (blind only to the veteran valid-accounts; detects every recruit) |
| vanguard | 0.73 / 0.85 | 0.77 / 0.87 | speed 0.09 → 0.45 (slow only on the AI pivot; isolates the recruit decoy in a flash) |
| sentinel | 0.94 / 0.97 | 0.94 / 0.97 | ~ unchanged (it holds the hard grounds already) |

`vanguard`'s beacon sensing stays `0.00`: it runs no patrol, so that is an absence, not a
hard-fought defeat — difficulty does not forgive it. `reference`'s recruit-ground defeats (the real
pivot: early isolation, treasure) stay at zero. The none < reference < vanguard < sentinel ordering
holds on both axes.

#### Acceptance

- Red-first: a tier that holds the easy ground but is beaten on a harder one is partly forgiven;
  one beaten on the easy ground is not; a capability never shown stays zero (structural gap).
- `ruff check` + `ruff format --check` + `pytest` (205) clean; snapshot drift guard passes.
- `console` lint + test (46) + build clean; the proficiency table shows the softened defeats
  (screenshotted).

#### Scope / not yet

- Amends ADR-026; no new ADR. The cost weights are fixed per level; a per-posture or continuous
  difficulty score is a possible later refinement, not taken here.
