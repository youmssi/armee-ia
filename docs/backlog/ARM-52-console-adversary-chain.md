### ARM-52 — surface the adaptive adversary's chain in the console

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-50/51 (the strategy chain), ARM-29 (the console)  ·  **Size:** S  ·
**Theme:** [vision §3](../vision/README.md) + §1 — rendre le système visible

#### Why

The adaptive adversary (ARM-50/51) was real but only legible in logs and tests. The vision
wants the system **seen**: here, the attacker's playbook — which approach it tries first, and
what makes it escalate.

#### What

- The snapshot carries `adversaryChain` (`console_data._adversary_chain`): each strategy in
  order, its MITRE technique, and the failure that escalates to the next. A test ties it to
  `lab/attacker/adaptive.STRATEGIES` so the display can never drift from the scripts the
  attacker actually runs.
- The console renders **« L'adversaire adaptatif »**: a numbered list — guess a weak password
  (T1110.001), then, on "aucun mot de passe du dictionnaire ne fonctionne", escalate to a
  replayed stolen account (T1078) — with the escalation edge drawn between them.

#### Behaviour

- The panel shows the two strategies, their techniques, and the amber escalation edge naming
  the failure reason; the last-resort strategy has no edge.

#### Acceptance

- A console test asserts the two steps, their techniques, the escalation edge's reason, and
  that the last strategy has no edge. The drift-guard test ties the snapshot chain to the real
  `STRATEGIES`. `pytest`, `ruff`, `vitest`, `eslint`, `tsc` clean.
- Real proof: the console panel captured from the committed snapshot.

#### Scope / not yet

- A static view of the chain's definition. Replaying a *live* adaptive run on the map — one
  approach visibly giving way to the next as it happens — waits on the scenario capture (a lab
  run).

#### Next

- Capture R3b as an episode and animate the escalation on the terrain replay.
