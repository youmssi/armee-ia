### ARM-30 — The defender's side of the competency core

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-22 (competency core)  ·  **Size:** S

#### Why

The competency core so far catalogued the *attacker's* methods. But this is a defence army: its
real competencies are the postures it already fields — the guard's containment, the early isolation,
the decoy, the tarpit. Mirroring the core onto the defender side lets a defending unit earn graded
proficiency the same way, measured from a defended run.

#### Decision ([ADR-023](../adr/023-competency-model.md), mirrored)

`bench/defense_catalogue.yaml` lists the defensive methods (maison), each graded by the real
`metrics.compute` measure it moves, on a real scenario as its training ground. `bench/defense.py`
loads it, checks it is sound (every method graded by a real measure on a real ground), and scores a
run: `defender_competency(measures, catalogue)` turns a defended run's measures into proficiency per
posture — directly for the 0..1 measures, "held or not" for the tarpit's seconds. Pure.

#### Behaviour

- `python -m bench defense-catalogue` renders the six postures (containment, early isolation,
  treasure protection, detection, deception, exhaustion), confirms the catalogue is sound, and shows
  that a fully-defended run masters every posture while an undefended run masters none.

#### Acceptance

- `load_defense_catalogue`, `check_integrity` and `defender_competency` are pure and unit-tested
  (sound catalogue; broken measure / training ground caught; defended vs undefended; held grade;
  ungraded when a measure is absent). ruff + full pytest green.

#### Next

- Build defender competency sheets from captured episodes; surface the defender catalogue in the
  console beside the attacker one.
