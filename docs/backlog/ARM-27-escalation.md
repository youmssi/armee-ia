### ARM-27 — Escalation soldier → elite: the hierarchy covers an assault

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-22 (competency), ARM-24 (plan)  ·  **Size:** S

#### Why

The vision's hierarchy: a soldier masters a standard baseline and handles it without calling anyone;
each rank above masters more; the elite commando masters nearly all and is deployed for the hard
assault when the lower ranks cannot cover a method. Until now the ranks were a description; this
makes them operate.

#### Decision ([ADR-023](../adr/023-competency-model.md))

`bench/roster.yaml` is the army's baseline competence by rank (lowest first). `escalation.assault`
assigns each method an objective needs to the *lowest* rank that masters it — so the elite is called
only for the hard parts — and reports the escalations and any gap (a method no rank masters, a new
competency to discover and train). Pure.

#### Behaviour

- `python -m bench assault --objective T1213` shows the exfiltration chain covered: the credential
  read handled at colonel level, the pivot and exfiltration escalated to the elite.
- The soldier handles its baseline (recon, brute force) without escalating; a method no rank masters
  is reported as a gap.

#### Acceptance

- `assault` and `load_roster` are pure and unit-tested (baseline per rank; hard methods escalate;
  a gap is reported; the soldier handles its baseline alone). ruff + full pytest green.

#### Next

- Close the loop: a gap found by an assault becomes an exploration target (discover → validate →
  promote → train → the rank now covers it). Proposer (c) LLM/Ollama as the elite's reasoning.
- Surface the roster and escalations in the console.
