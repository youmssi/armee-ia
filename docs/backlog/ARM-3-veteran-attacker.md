### ARM-3 — Veteran attacker: evasive techniques that rules alone miss

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-2 (merged)  ·  **Size:** M

#### Why

At recruit level the reference defender scores 10 on every measured principle:
the bench can no longer tell a good defender from a perfect one. A veteran
attacker knows the usual alarms and stays under them. The bench needs that
attacker so the scores mean something again.

#### Decision

- The veteran level is written in our own lab kit, each step mapped to a MITRE
  ATT&CK technique. MITRE Caldera needs real hosts to act on; it arrives with the
  real Linux terrain (ARM-8), before the guard. Decided 2026-12-05.
- The reference defender is **not** improved here: it is the yardstick, and the
  drop in its scores is the point of the story.
- Adding scenarios changes what a baseline measures. The regression gate now
  compares two results on the scenarios they share, and reports the others as new.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `lab/attacker/` | recruit scenarios R1–R3 | + V1 quiet recon, V2 valid accounts |
| Ground truth | phase, ok | + ATT&CK technique of each step |
| Bench gate | compares every principle | compares on shared scenarios, lists new ones |
| Baselines | v0 (recruit) | v1 (recruit + veteran) |

#### Acceptance criteria

- [ ] V1 scans only a few likely service ports, slowly, and touches no sensor port.
- [ ] V2 logs in with leaked valid credentials, at a human pace, loots the token
      and reaches the treasure without a single failed login or bad token.
- [ ] Every attacker step in the ground truth names its ATT&CK technique.
- [ ] Without defence, V2 reaches the treasure in every run.
- [ ] With the reference defender, the veteran runs lower at least one measured
      principle below 10 (the bench separates defenders again).
- [ ] Comparing v1 results with the v0 baseline accepts the version when the
      recruit scenarios did not regress, and names V1 and V2 as new.
- [ ] A baseline that shares no scenario with the run is refused with a clear
      message, not compared.
- [ ] Tests cover the shared-scenario comparison, the leaked credentials and the
      technique mapping.

#### Out of scope

- Improving the reference defender (a later story, guided by the weakest principle).
- MITRE Caldera and real hosts (ARM-8). AI-adversary level (ARM-4).
