### ARM-33 — Grade containment from a real Caldera run

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-32 (defender grades)  ·  **Size:** XS

#### Why

ARM-32 graded the defender tiers, but containment (Coupe-Feu / `foothold_contained`) stayed `—`: no
captured run covered a scenario where that measure is eligible. The containment ground is the real
MITRE Caldera operation (`RRC-caldera-pivot`), so capturing one defended run there closes the gap.

#### What

Captured a defended run — `python -m bench episode --terrain real --scenario RRC-caldera-pivot
--defense vanguard` — over the real OpenSSH / PostgreSQL / nginx terrain with a real Caldera
operation and the guard enforcing containment. The run was contained (`foothold_contained: 1.0`), and
the snapshot regenerated so the `vanguard` tier is now graded on containment.

#### Behaviour

- `bench defender-grades` now shows a `vanguard` row mastering Coupe-Feu (1.00) — the only tier that
  does — alongside early isolation, treasure protection and detection. The console matrix shows the
  same third row.

#### Acceptance

- The committed episode records `foothold_contained: 1.0`; the regenerated snapshot carries the
  vanguard grades; the drift guard holds. Python + console gates green.

#### Next

- Proposer (c) LLM/Ollama as the elite's reasoning; interactive console panels.
