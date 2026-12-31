### ARM-72 — consolidation of the scoring arc

**Type:** chore  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-63 … ARM-71 (the scoring arc)  ·  **Size:** S  ·
**Theme:** [vision §2](../vision/README.md) — keep the scoring arc coherent before opening new fronts

#### Why

Closing the scoring arc (breadth → quantity → speed → worst-case → difficulty → legibility). A pass
to clear debt the arc left, harden the invariants on the real snapshot, and confirm the doctrine and
ADR read coherently — so the next arcs build on a clean base.

#### What

- **tests/test_defense.py** — the breadth test still computed a per-posture `grounds` intersection,
  a mechanism ARM-68 removed; it fell back to a bare id but carried dead logic. Simplified to the
  single-ground form it actually uses.
- **tests/test_console_data.py** — a new invariant on the committed snapshot: every score carries
  its provenance (`worst` keys match `scores`), a structural gap is exactly a zero (an absence,
  never a softened score), and no score escapes `[0, 1]`.
- **bench/README.md** — the defender paragraph still named six postures and claimed reference
  "demonstrates five of the six"; brought to the nine postures and the worst-case reality (reference
  holds deception outright but, judged at its worst case, only a slice of the nine).

#### Coherence review (no change needed)

- **ADR-026** reads as a dated changelog; the ARM-67 revision already flags that ARM-68 supersedes
  its `grounds` workaround, and each revision's numbers are the state at that revision.
- The per-posture `grounds` field is gone from the catalogue YAML and from the grading; the only
  `grounds` left in `defense.py` is `check_integrity`'s local list of valid training grounds.
- `defender_competency` (scenario-blind, per-run) is still used by the `run.py` doctrine gate — kept.
- Doctrine and vision carry no stale posture counts or best-run language.

#### Acceptance

- `ruff check` + `ruff format --check` + `pytest` (206) clean; the snapshot drift and new invariant
  guards pass. No behaviour change — a pure consolidation.
