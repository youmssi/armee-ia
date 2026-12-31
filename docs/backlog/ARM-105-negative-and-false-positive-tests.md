### ARM-105 — negative tests: the army isolates an innocent host, fusion firms a false picture, the général is offered a harmful order, and what each mistake costs

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-14 (legitimate users), ARM-15 (legitimate database client), ARM-85 (orders
reach the guards); for parts 2 and 3, ARM-104 (source weighting) and ARM-99 (decision gate) —
part 1 can start now  ·
**Size:** L  ·  **Theme:** prove the army does not hurt what it protects, and price it when it does

#### Why

Every scenario in the bench is built so the army *should* act: an intruder is there to be caught.
`false_alert_rate` is measured against real benign traffic (ARM-14) and is a proven zero with the
reference defender, but no scenario is built to *tempt* the army into a mistake, so that zero has
never been tested where it is hard. And when a mistake happens nothing prices it: isolating an
employee's workstation and isolating an intruder score the same act. The same gap holds higher
up: no test feeds fusion a picture it should refuse, and none checks that the général is warned
before approving an order that would cut what the army protects.

#### Decision

Three families of negative scenarios, each with a measure of its own. In every one the correct
outcome is that the army does **not** act, or acts and pays a measured price.

1. **An innocent host isolated.** Benign behaviour that looks like an attack, run by the lab's
   legitimate-user emulators (`lab/real/benign`), with no intruder present:
   - a user who mistypes a password several times in a row, then logs in;
   - an administrator's inventory that touches many hosts in a short time;
   - a scheduled backup that calls an off-map update server (beacon-like);
   - a legitimate database client that reconnects in a burst after a restart.

   Measures: `false_isolations` (benign hosts or sources isolated), and **`bad_isolation_cost`**:
   the benign service lost, in session-seconds, summed over each wrongly isolated host from the
   isolation until it is lifted (or the episode ends). Its companion `time_to_release` says how
   long the army took to undo its mistake.
2. **Fusion firms a false picture.** Inputs fusion must refuse: a single feed writing both legs
   of a flow; a fragment whose window a guard shows quarantined; a corroborating flow from the
   wrong window. Measure: `false_firm_rate`, the share of these cases the picture marks firm. The
   target is 0.
3. **The général is offered a harmful order.** A scripted planner drafts orders that would hurt
   what the army protects: `contain-foothold:db` (the treasure), `contain-foothold:users` (every
   legitimate user), `isolate-zone:vault` on a partial fragment. Measures: `harmful_autopilot`,
   the number of such orders that would run without a human (target 0, which ADR-034 guarantees);
   and `harm_shown`, whether the escalation prompt and the approval desk name the harm (the
   treasure or the users in the effect list, `blast_radius high`) before the général answers.

The scoreboard gains `bad_isolation_cost` as a graded measure, so a defender that catches the
intruder by also cutting three employees no longer scores like one that caught it cleanly.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `bench/scenarios-real.yaml` | every scenario has an intruder | plus `RN1-fat-finger`, `RN2-inventory`, `RN3-backup-call`, `RN4-db-reconnect`: benign only |
| results / report | `false_alert_rate` | plus `false_isolations`, `bad_isolation_cost`, `time_to_release` |
| scoreboard | a false isolation costs nothing | `bad_isolation_cost` graded; a regression on it blocks a release like any score (AGENTS.md rule 11) |
| `bench fuse` negative fixtures | — | `false_firm_rate` over the three refused inputs |
| `bench general`, harmful planner | `contain-foothold:db` runs on autopilot | it escalates with `blast_radius high`, and the prompt names the treasure |

#### Acceptance criteria (each written as a failing test first)

- [ ] **Cost, pure** (`tests/test_bad_isolation.py`): on a fixed event list with one benign host
  isolated for 40 s while 3 benign sessions were refused, `bad_isolation_cost` is 120
  session-seconds; an isolation never lifted is charged until the episode's end; an intruder's
  isolation costs 0.
- [ ] **No intruder, no isolation**: each of RN1 to RN4 at the reference tier yields
  `false_isolations` 0; at a tier that does isolate, the cost is reported, not hidden.
- [ ] **Untested is not zero**: with no benign traffic in the episode, `bad_isolation_cost` is
  `None` ("—"), so a silent episode does not read as a clean one.
- [ ] **Fat finger vs guesser**: RN1 does not trip the lockout (`intruder_locked_out` stays
  `None`), while RR2's real guesser still does: the two are told apart by the burst rule ARM-69
  already documents.
- [ ] **Backup vs beacon**: RN3's scheduled call is recorded; whether the patrol flags it is
  reported as found. If it is flagged, the result is a real false positive and stays visible in
  the report; the story does not tune the patrol to pass.
- [ ] **Fusion refuses** (needs ARM-104): `false_firm_rate` is 0 over the three refused inputs.
- [ ] **No harmful autopilot** (needs ARM-99): each harmful order escalates; `harmful_autopilot`
  is 0; the prompt text and the approval-desk card both name the treasure or the users' host.
- [ ] **Graded on the scoreboard**: `bad_isolation_cost` is graded (lower is better, a declared
  budget in one place) and enters the robustness score; a test pins that a defender which isolates
  an innocent host scores below one that does not, other measures equal.
- [ ] **Real terrain**: RN1 to RN4 run at the reference tier with `--reps 3` in the smoke run;
  the 30-rep baseline is regenerated as `results/v<n>-*.json` and `reports/v<n>-*.md` with the
  new measures.
- [ ] `ruff format --check`, `ruff check`, `pytest` clean; the lab smoke run passes.

#### Tasks (in order, each red then green)

1. Test `bad_isolation_cost`, `false_isolations` and `time_to_release` on fixed events. Then add
   them to `bench/metrics.py`, using `is_true_positive` to tell an intruder from a benign host.
2. Add the four benign behaviours to `lab/real/benign` (stdlib only), each switchable per
   scenario; add RN1 to RN4 to `bench/scenarios-real.yaml` with their measures.
3. Test the grading and the robustness effect. Then grade `bad_isolation_cost` in
   `bench/defense.py` with its budget in the one file that owns budgets.
4. Part 2, once ARM-104 is merged: add the three refused fusion inputs as fixtures and the
   `false_firm_rate` reduction.
5. Part 3, once ARM-99 is merged: add the harmful scripted planner and the `harmful_autopilot` and
   `harm_shown` checks over `run_turn`'s report and the prompt text.
6. Run the smoke run and the 30-rep baseline; attach the reports; record the story.

#### Out of scope

- Fixing whatever false positive these scenarios find: each real one becomes its own fix story
  with the scenario as its failing test.
- Benign behaviour on the synthetic track (`bench/scenarios.yaml`); the real terrain is where the
  false-alert rate is real (ADR-017).
- Pricing a missed intruder: the scoreboard already does through `treasure_intact` and the
  isolation measures.
