### ARM-69 — locking the gate: a posture for the enforced lockout

**Type:** feat  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-7 (guard), ARM-9 (guard mesh), ARM-14 (legitimate user), ADR-026  ·  **Size:** M  ·
**Theme:** [vision §2](../vision/README.md) — élargir ce que l'armée sait faire, scored honestly (naming ≠ enforcing)

#### Why

The defender already *names* a password-guesser after a burst of failed logins and writes its
address into the isolation order (the `password_guessing` rule, ADR-013). But naming is not
shutting the gate: the lock holds only where a guard sits on the **entry host** to drop that source.
A tier whose shield covers only the treasure names the guesser and then watches it log in anyway.
No posture captured that difference — the ninth does.

#### What

- **bench/metrics.py** — new measure `intruder_locked_out`: `1.0` when no named true-positive
  guesser gets a login past a short settle window (`LOCKOUT_SETTLE_S`) after it was named (the gate
  held), `0.0` when one still does (named but not enforced), `None` when none was ever named.
- **bench/scenarios-real.yaml** — `RR2-password-guessing` grades `intruder_locked_out`.
- **bench/defense_catalogue.yaml** — ninth posture `D-VERROU` (*Locking the gate*), `held` grade on
  the `R2-password-guessing` ground.
- Real captures: `vanguard` and `sentinel` on `RR2` (the guard mesh enforces the lock);
  `none`/`reference` measures recomputed from their committed events. Snapshot regenerated.

#### Behaviour (committed real captures)

| tier | intruder_locked_out | why |
| --- | --- | --- |
| none | — | no defender, so no guesser is ever named |
| reference | 0.0 | names the guesser at ~16s, but with no guard on the entry host it logs in at ~57s |
| vanguard | 1.0 | the guard mesh drops the named source; no login gets through |
| sentinel | 1.0 | same, plus the patrol |

No new enforcement code: the lock reuses the guard's existing source-drop (`ip saddr … drop`). The
story is a measure that makes the already-real difference between *named* and *enforced* visible.

#### Acceptance

- Red-first metrics tests: a named guesser that logs in again scores `0.0`; one shut out scores
  `1.0`; no guesser named is `None`; a legitimate source named by mistake does not count.
- `ruff check` + `ruff format --check` + `pytest` clean; snapshot drift guard passes.
- `console` lint + test + build clean; the proficiency table shows the ninth posture (`verrou`),
  reference `0.0` against vanguard/sentinel `1.0` (screenshotted).
- Catalogue integrity clean; coverage denominator is now nine.

#### Scope / not yet

- Amends ADR-026 (ninth posture); no new ADR — the enforcement mechanism is ARM-7/ARM-9.
- The settle window is a fixed constant; a per-ground tune is not needed here.
