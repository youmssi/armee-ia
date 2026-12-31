# ADR-029: the command autonomy gate — human-on-the-loop, deterministic

- **Status:** superseded by ADR-034 (the scalar threshold; the order levels and the approval rule carry over)
- **Date:** 2026-12-31
- **Arc:** B (human command, ADR-028) — lead story ARM-75

## Context

The army's reflexes are autonomous by design: a guard isolates a machine on its own, in under a
second (ADR-011/012). But the owner wants the higher, strategic decisions to stay a **human's**
call: the AI advises and drafts a strategy on request, and a human général decides whether it
runs. ADR-028 set this direction and left one question to this story: **the granularity of the
autonomy threshold**.

## Decision

An **order level** ranks an action by how consequential it is, grounded in the army's own
hierarchy rather than an abstract scale, least to most:

| Level | Meaning | Who acts today |
|---|---|---|
| `OBSERVE` | sensing and reporting only; no state change | the patrol |
| `CONTAIN` | isolate one compromised foothold | the guard's reflex (ADR-011/012) |
| `MANEUVER` | a zone-wide or multi-host action (isolate a zone, set decoys) | — |
| `DOCTRINE` | change the durable playbook the army trains on | a reviewed PR (`promote.py`) |

The **autonomy threshold** is the first order level that requires a human. `route(level)` returns
`auto` when `level < threshold` and `escalate` otherwise. The default threshold is **`MANEUVER`**:
observing and containing stay on autopilot (consistent with "reflexes at the edge"), while
manoeuvres and doctrine changes escalate to the human général.

The governance rule is deterministic (`may_run`): an action runs **only** if it is below the
threshold (autopilot) or a human has **approved** it. A drafted proposal always starts `pending`
with no approver — drafting is advising, never deciding. `approve`/`reject` record who decided
and why, and **refuse the machine ids** (`engine`, `ai`, `autopilot`), so the AI can never
approve its own draft. The threshold is a parameter: a général who trusts the engine more lifts
it, one who trusts it less lowers it.

This reuses the reason-gated pattern of the adversary chain (ARM-51) on the command side, and
makes the whole command loop auditable: every escalated action carries its rationale, its
decision and its approver.

## Consequences

- The human stays in control of consequential actions, and the system stays deterministic — no
  action is taken on the AI's say-so above the threshold. This underpins the project's legitimacy.
- The core is pure and in-memory (`bench/command.py`), tested with no lab. This lead story is the
  **governance backbone**; follow-ups wire it to hq's roll-up (the after-action report per
  decision) and to a console surface where the général reviews, approves, rejects and sets the
  threshold.
- The order-level scale is the proposed granularity; it is a parameter and a small enum, so it is
  cheap to retune if the owner wants finer or coarser levels.

## Alternatives considered

- **A numeric 0–1 autonomy score.** Rejected for the lead story: an opaque number is harder to
  audit and to explain than named levels tied to real actions. The scale can still gain
  intermediate levels later.
- **Gate only doctrine changes.** Too narrow: a zone-wide manoeuvre is consequential enough to
  deserve a human, and `promote.py` already routes doctrine through a reviewed PR.
