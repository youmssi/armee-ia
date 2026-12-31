### ARM-71 — the console explains each worst-case score

**Type:** feat  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-68 (worst-case), ARM-70 (difficulty), ADR-026  ·  **Size:** S  ·
**Theme:** [vision §2](../vision/README.md) — make the best→worst-case shift legible, not just correct

#### Why

ARM-68/70 made the score honest (worst-case, weighted by difficulty, structural gaps unforgiven) but
the console showed a bare number. A reader could not tell a `0.00` the tier *never earned* (no
patrol → no beacon sensing) from a `0.00` it was *beaten into* on a ground it otherwise holds, nor
which fight set a score.

#### What

- **bench/defense.py** — `tier_competency_detail` returns, per posture, the worst-case `score` plus
  its provenance: the decisive `ground`, that ground's `level`, and `structural` (a capability never
  demonstrated vs a hard-fought defeat). `tier_competency` now derives its scores from the detail,
  so there is a single aggregation.
- **bench/console_data.py** — the snapshot's `defenseGrades` carry a `worst` map alongside `scores`.
- **console** — a structural gap reads dimmed and italic (`.gap`), a defeat reads upright, and a
  hover names the decisive ground + level; the blurb explains difficulty weighting and the
  absence-vs-defeat distinction.

#### Behaviour (committed snapshot)

- `none` — every posture italic: it never demonstrated anything.
- `reference` — CHASSE / GARDE upright `0.00` (holds them elsewhere, beaten on the recruit pivot);
  VERROU italic `0.00` (names a guesser but never enforces a lock); GUET `0.25` and VITESSE `0.34`
  upright (defeats forgiven by difficulty).
- `vanguard` — CIEL italic `0.00` (no patrol); VITESSE `0.45` upright (slow only on the AI pivot).

#### Acceptance

- Red-first: the detail names the decisive ground, its level, and the structural flag; a never-shown
  capability is `structural: true` at zero, a forgiven defeat is `structural: false` in `(0,1)`.
- `ruff check` + `ruff format --check` + `pytest` (206) clean; snapshot drift guard passes.
- `console` lint + `vitest` (47 — a new test sets a structural gap apart from a forgiven defeat) +
  build clean; the proficiency table screenshotted (italic gaps vs upright defeats).

#### Scope / not yet

- Surfacing only; no scoring change (amends ADR-026). The hq général view still rolls up runs, not
  the robustness score — a candidate for a later story.
