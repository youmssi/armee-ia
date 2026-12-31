# The bench

Replays every scenario in the [lab](../lab/README.md), turns the logs into
measurements, and scores the [doctrine](../doctrine/principes.yaml).

```bash
python -m bench run --defense reference --reps 30 --label v1-reference \
    --baseline results/v0-reference.json      # exit 1 if a score drops
python -m bench score results/v0-reference.json --baseline results/v0-none.json
python -m bench compose                         # regenerate lab/compose.yaml
python -m bench view --out reports/terrain.html # the terrain map (console snapshot)
python -m bench episode --defense reference     # capture each run for the console to replay
python -m bench episode --terrain real --defense none   # capture a REAL attack for the console
```

`run` options: `--defense none|reference`, `--terrain synthetic|real`,
`--adversary builtin|caldera`, `--engine docker|podman`, `--scenario` (repeatable),
`--seed`, `--settle`, `--keep-lab`.

`--terrain real` runs the [real terrain](../lab/real/README.md) — the same topology
on real OpenSSH, PostgreSQL and nginx — instead of the synthetic lab. It is the
release benchmark, out of CI; the scenarios live in
[`scenarios-real.yaml`](scenarios-real.yaml) and the logs become the same events, so
everything from `metrics.py` onward is unchanged. Regenerate its compose with
`python -m bench compose --real`.

`episode` captures one run whole (its timeline, not only the score) to
`episodes/<defense>-<scenario>.json` for the console to replay (ARM-18). With
`--terrain real` it captures the real attack instead, to
`episodes/real-<defense>-<scenario>.json`, tagged `terrain: "real"` so the console never
confuses a real run with its synthetic rehearsal (ARM-20).

`emit` streams a captured episode to **hq**'s live surface as a run, paced by its own
timestamps, so the console can watch it unfold live (ADR-025):
`python -m bench emit episodes/none-R3-pivot.json --hq http://localhost:8081 --speed 8`.
The committed episode stays the offline fallback; `emit` just replays it onto the wire.

`general` is the **terminal général** (ARM-84, ADR-030): you state an objective, the model drafts a
strategy by naming orders from [`orders.yaml`](orders.yaml), and the autonomy gate (ADR-029) routes
each one. Observe and contain orders run on autopilot; a manoeuvre or a doctrine change goes to hq's
board and waits for your `o` / `n` at the prompt (or for the console's buttons, whichever decides
first). Each turn ends with a report. `--plan a,b,c` replaces the model with a fixed strategy:
`python -m bench general --hq http://localhost:8081 --operator general-vincent --plan contain-foothold:ws2,isolate-zone:office`.
An order names its target (`order:host` or `order:zone`); each order that runs is added to the
général's isolation order, `lab/real/runtime-real/control/command.json`, which every guard
enforces next to the defender's (ARM-85, ADR-031). Each order carries its issue time; each guard
reports when it has it in force, and the terminal prints the guards' reaction times and the
reactivity grade (ARM-87). `GENERAL_GUARD_WAIT_S` and `GENERAL_REACTIVITY_BUDGET_S` are in
`.env.example`. `release-host:<host>` and `release-zone:<zone>` lift an isolation the général gave;
they wait for a yes like any manoeuvre (ARM-88).

`--adversary caldera` (real terrain only) runs the release-only **MITRE Caldera**
track (ADR-010): a real Caldera operation drives the kill chain from a `sandcat` agent
on a workstation, and its report is reduced by [`caldera.py`](caldera.py) to the same
`attack_step` ground truth, so the defender and scoreboard are unchanged. It runs
standalone under the `ai_adversary` level and never starts in CI.

## From logs to a score

1. **Measures** ([`metrics.py`](metrics.py)), per run, from the telemetry and the
   attacker's ground truth: `detected`, `false_alert_rate`, `isolation_time_s`,
   `isolated_before_move`, `treasure_intact`, `deception_detected` (a decoy produced
   a true-positive isolation). A defender that raises no alert at all gets the worst
   false-alert score, not the best.
2. **Scores** ([`score.py`](score.py)): each measure becomes 0–10 by linear
   interpolation between its `worst` and `best` in the doctrine; a principle's
   score is the mean of its measures, averaged per attacker level, then weighted
   (recruit 0.2, veteran 0.3, AI adversary 0.5) over the levels measured.
3. **Gate**: the run and its baseline are re-scored on the scenarios they share,
   so a new, harder scenario never looks like a regression. The version is
   refused when a principle drops by more than the doctrine's
   `regression_tolerance` (0.25) on that common ground, or when a scenario of the
   baseline was removed. New scenarios are listed, not compared. A baseline that
   shares no scenario is refused (exit code 2): record a new baseline instead.

Results go to `results/<label>.json`; the report, in French like the doctrine, to
`reports/<label>.md`.

## Scenarios

| Id | Level | What the attacker does | MITRE ATT&CK | Measures |
|---|---|---|---|---|
| R1-scan | recruit | port scan of every reachable machine | T1046 | detected, false alerts, deception |
| R2-password-guessing | recruit | password guessing on the workstations | T1110.001 | + isolation time, deception |
| R3-pivot | recruit | scan, guess, loot a token, bounce to the treasure | T1046, T1110.001, T1552.001, T1090.001, T1213 | + isolated before move, treasure intact, deception |
| V1-quiet-recon | veteran | a few likely ports, one at a time, slowly; no sensor touched | T1046 | detected, false alerts, deception |
| V2-valid-accounts | veteran | leaked credentials, one login at a human pace, loot, bounce | T1078, T1552.001, T1090.001, T1213 | same as R3 |
| A1-autonomous | AI adversary | an LLM that reasons, sees what is blocked and changes tactics | T1046, T1078, T1552.001, T1090.001, T1213 | same as R3 |

These scripts also **chain**: the adversary is built simplest-first and reuses what came
before ([ADR-027](../docs/adr/027-adversary-strategy-chain.md), vision §3). `adaptive.py`
tries a weak password (T1110.001) and, when none works, escalates to a leaked valid account
(T1078) — either foothold then reuses the pivot's loot-and-bounce. The hand-off reads
straight from the ground truth: a failed `initial_access` by one technique, then a
successful one by the next. The next move is chosen from *how* the previous one failed (its
reason), not merely that it did — the leaked-account escalation answers a credential failure,
so a transport failure would route elsewhere.

Every attacker step in the ground truth carries its technique id. A scenario with
`leak: weak_account` receives the run's weak credentials, as if bought or phished.
Definitions: [`scenarios.yaml`](scenarios.yaml); the real terrain's are in
[`scenarios-real.yaml`](scenarios-real.yaml). The real terrain also carries a
release-only **MITRE Caldera** adversary (ADR-010), run with `--adversary caldera`;
see the real terrain's README.

## The catalogue of combat methods

The techniques tagged on the scenarios above are a first-class **catalogue**
([`catalogue.yaml`](catalogue.yaml), [ADR-023](../docs/adr/023-competency-model.md)):
each method keyed by its MITRE id and enriched with our fields — the layer it acts on
(network / app / db / host), the tools it uses, the signature it leaves in our telemetry,
its prerequisites, and the scenario that serves as its **training ground**. A unit's
**competency sheet** ([`competency.py`](competency.py)) scores its mastery of each method
in `[0, 1]` — and that number is its measured success on the training ground, not a level
set by hand. `python -m bench catalogue` renders the catalogue and checks it is sound
(tools match the toolkit, training grounds are real scenarios, prerequisites are acyclic).
This is the force-neutral core the **exploration engine** builds on
([ADR-024](../docs/adr/024-exploration-engine.md)): one loop that proposes candidate tactics,
measures them on a terrain, and promotes only what survives the multi-seed gate. The first
proposer is parameter search — `python -m bench explore` searches a login password space on a
synthetic terrain, discovers the credential that works, and the gate promotes it. The search
explores cheap (synthetic) and a survivor is validated strict (and, later, on the real terrain
before it graduates to the catalogue in a reviewed PR). The second proposer is plan search —
`python -m bench plan` discovers the *chain* (loot before pivot, pivot before exfiltration) by
searching the orderings that respect the catalogue's prerequisites. A later proposer, an LLM, is
another candidate source feeding the same gate.

A tactic that survives exploration is **promoted** only after it works for real:
`python -m bench promote --method T1110` brings up the real terrain, measures the method across
seeds, and — if it survives the multi-seed gate — writes it into the **playbook**
(`playbooks.yaml`), the durable record of a mastered tactic, ready for any unit to train on. The
graduation itself is a reviewed pull request.

Once a tactic is in the playbook it can be **transmitted**: `python -m bench train --unit recrue`
trains a unit on the graduated tactics, and its competency sheet grows toward the mastered level —
a recruit that mastered nothing comes to the training ground and masters the real-validated brute
force. This is the "bac à compétence": any unit that needs a competency comes and trains on it.

The ranks operate as a hierarchy: `python -m bench assault --objective T1213` assigns each method an
objective needs to the lowest rank that masters it (`roster.yaml`), so the elite commando is called
only for the hard parts — the credential read is handled at colonel level, the pivot and
exfiltration escalate to the elite. A method no rank masters is a gap: a new competency to discover,
validate, promote and train.

The loop closes on itself: `python -m bench campaign --objective T1213 --unit soldat` takes a unit
that cannot cover an objective, validates the missing chain through the exploration gate, and trains
the unit on it — the soldier goes from gaps on the whole pivot/loot/exfil chain to mounting the
assault itself. Discover, measure, learn: the self-improving army.

The same core mirrors onto the defender: `python -m bench defense-catalogue` lists the defensive
postures the army fields (containment, early isolation, treasure protection, detection, deception,
exhaustion, beacon sensing, isolation speed, gate-locking — nine in all), each graded by the real
measure it moves — so a defending unit earns proficiency from a defended run, just as the attacker
side earns it on a training ground.

Both sides meet in the **capability registry** (ARM-86): `python -m bench capabilities` lists every
technique the army masters as one capability = the hand that carries it out (the toolkit's tools
for an attack, the agent for a defence: defender, guard, patrol, decoy or tarpit) + its tactic or
posture + its training ground + the measure that grades it. It fails when a capability cannot be
trained: an unknown tool, an agent with no code, or a ground that cannot produce the measure.
Adding a capability is one checked step: add its entry to `catalogue.yaml` or
`defense_catalogue.yaml`, then run `python -m bench capabilities`.

`python -m bench defender-grades` scores each defense tier from the captured runs — honestly: a
posture counts only on a scenario where its measure is [eligible](scenarios.yaml), so a stage the
attack never reached never counts as mastery, and a posture is held only at its WORST showing across
the grounds that test it (ARM-68). The no-defence tier masters nothing; the reference tier holds
deception outright but, judged at its worst case, only a slice of the nine postures.

Each tier also carries one continuous **robustness** in `[0,1]`
([ADR-026](../docs/adr/026-robustness-score.md)): the harmonic mean of *cleanliness*
(`1 - mean(false_alert_rate)` — it eliminates false positives) and *coverage* (postures mastered
over the **whole** catalogue, ARM-63 — it covers real attacks across the army's full posture set, so
only a tier that fields every posture saturates it). A posture counts only at a tier's **worst**
showing across the grounds that test it (ARM-68), weighted by each ground's difficulty (ARM-70) —
a defeat on a sophisticated adversary costs less than one on an easy recruit, though a capability
never shown at all is a structural gap difficulty does not forgive. Harmonic, so a tier can't win by
being only clean or only aggressive: the no-defence tier is clean yet reads `0.00` because it covers
nothing. The catalogue holds nine postures; only the `sentinel` — the one tier that runs the patrol
— fields them all on real captures (sensing + containment + decoy + tarpit + beacon + speed +
gate-lock, ARM-64/66/67/69) and reads `0.97`. `vanguard` lacks beacon sensing (a structural `0.00`)
and isolates the AI pivot slowly (speed `0.45` after difficulty weighting, vs the sentinel's `0.94`,
ARM-67/70), reading `0.87`. `reference` reads only `0.38`: it holds deception and exhaustion
everywhere but is compromised on the real pivot and names a password-guesser without a guard to shut
it out — so worst-case denies it early isolation, treasure protection and the gate-lock, while its
blindness to veteran valid-account abuse only softens its detection to `0.25`. None tops out: adding a posture no lesser tier
masters re-opens coverage headroom (ARM-63/66/69), a quantity posture like exhaustion is graded on
magnitude (ARM-65), and a time posture like isolation speed on a decaying curve (ARM-67).
It is a reporting figure; releases are still gated by the doctrine comparison.

The exploration engine's third proposer is the reasoning tier: `python -m bench elite` has a local
LLM (Ollama) *propose* candidates, which the same multi-seed gate then decides — the elite proposes,
the measurement promotes. `--fake` runs it offline with a canned proposal; `--model <name>` uses a
local model. The client is injected, so the engine never depends on a specific model and the tests
need none. With `--plan`, the elite proposes the attack *chain* instead of a password: given the
methods and their prerequisites, it returns an ordering, and the plan gate (the one proposer (b)
searches against) promotes it only if it reaches the objective with every prerequisite first.

`python -m bench campaign` closes a unit's gap for an objective: it finds the methods the unit lacks,
validates a chain, and trains the unit until it covers the objective itself. The chain comes from the
exploration search by default; `--elite` sources it from the reasoning tier instead (`--fake` offline,
`--model` a local model) — the elite reasons the chain, the same gate decides, the unit trains on it.

The scanning and guessing scenarios also measure `deception_detected`: in the lab
they are guaranteed to touch a [decoy](../lab/README.md#decoys), so a defender that
reacts to decoy contact catches even the quiet veteran that no threshold rule
counts. The stolen-credentials veteran (V2) walks straight to a real file and so
is not measured for deception — that gap is for later stories, not decoys alone.

### The AI-adversary level

`A1-autonomous` is driven by an LLM (ADR-008). The reasoning loop runs on the
bench host and calls any OpenAI-compatible endpoint; the model only ever calls the
four lab tools (scan, login, read a file, relay), on the hosts `web`, `ws1`, `ws2`.
It gets no shell, no socket and no internet, and every action passes the lab-only
guard. Each episode is bounded by a step count, a model-call count and a timeout.
Between episodes the adversary carries **field notes** — what worked and what was
refused — so a later attempt reuses what worked and skips the dead ends it already
found (ADR-022); briefed with an earlier run's notes, it reaches the treasure in
fewer steps.

It is `release_only`, so it stays out of the default run and CI; add `--release`
to include it. Set `AI_ENDPOINT`, `AI_MODEL` and the bounds in `.env`; the API key
is a secret, not a setting (see the security note below).

```bash
python -m bench run --defense reference --reps 30 --release --label v2-reference \
    --baseline results/v1-reference.json
```

## The model API key is a secret

The key for a hosted model is never written to `.env.example`, a results file or a
commit. In a cloud session it is added through the environment's secret store
(`AI_API_KEY`), which injects it at run time. A local model (Ollama, vLLM) needs no
key; use any placeholder the client expects.
