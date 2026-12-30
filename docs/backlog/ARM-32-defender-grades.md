### ARM-32 — Grade each defender tier on its eligible measures

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-30 (defender core), ARM-31 (console defender)  ·  **Size:** S

#### Why

The defender catalogue listed the postures but showed no proficiency. A tier's competence should be
*measured* from its runs — but honestly: measures like `treasure_intact` read 1.0 even with no
defence when the attack never reached that stage, so grading from raw runs would over-credit the
no-defence tier. Each scenario already declares which measures it is allowed to produce, so a posture
can be graded only where its measure is eligible.

#### Decision

`defense.tier_competency(episodes, catalogue, scenario_measures)` scores each tier's proficiency per
posture, counting a run only where the posture's measure is eligible for that scenario, and taking
the best demonstrated on an eligible ground. `load_scenario_measures` reads the eligibility from the
scenario files. The snapshot gains `defenseGrades`; `bench defender-grades` prints the tier × posture
table; the console renders it as a "Proficiency démontrée par tier" matrix.

#### Behaviour

- From the captured runs: `none` masters nothing (0.00, never credited with treasure protection on a
  scan it never reached); `reference` demonstrates five postures (1.00). Containment stays `—`:
  `foothold_contained` is eligible only on a scenario no captured run covers.

#### Acceptance

- `tier_competency` is pure and unit-tested (eligibility gates the credit; best-demonstrated
  aggregation). The snapshot carries honest grades (drift guard holds). The console matrix is
  unit-tested. Python + console gates green; `next build` clean; screenshot captured.

#### Next

- Capture a run on the containment ground so coupe-feu can be graded too. Proposer (c) LLM/Ollama.
