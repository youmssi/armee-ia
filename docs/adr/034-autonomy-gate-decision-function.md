# ADR-034: the autonomy gate decides from an order's effect, not only its level

- **Status:** accepted
- **Date:** 2026-12-31
- **Story:** ARM-99 (Arc B follow-up)
- **Supersedes:** the scalar threshold of ADR-029. ADR-029's order levels, its "only a human
  approves an escalated order" rule and its refusal of the machine ids all carry over.

## Context

The autonomy gate (ADR-029, `bench/command.py`) routes one of the général's orders by comparing
its **order level** to a single **threshold**: `route(level) = auto` when `level < threshold`
(default `MANEUVER`). A design review found three gaps in that rule, all visible in today's code:

1. **The level bounds the kind of order, not its effect.** `contain-foothold` is `CONTAIN`
   whatever host it names, so `contain-foothold:db` isolates the treasure, and
   `contain-foothold:users` cuts every legitimate user's host on three zones, both on autopilot.
   `isolation_for` already knows exactly which hosts and addresses an order cuts (ADR-031); the
   gate never asks.
2. **The level ignores how sure the army is.** Arc D now tags what hq holds as confirmed or
   partial (ADR-032, ADR-033, ARM-95). A `CONTAIN` order built on a partial fragment carried in
   from a blackout runs exactly like one built on a live, corroborated observation.
3. **The threshold is an unguarded setting.** It is a command-line flag of `bench general`
   (`--threshold`) and a field hq's board is seeded with. Raising it widens what runs without a
   human, and nothing records who changed it, when, or what then ran alone. An autopilot order
   whose hq record fails is still carried out (`run_turn` notes "non consigné" and executes).

## Options considered

1. **Keep the scalar threshold, add finer levels** (split `CONTAIN` into "contain a workstation"
   and "contain a server"). Pros: smallest change. Cons: the level is a label in `orders.yaml`,
   fixed per order id, while the effect depends on the target; every new host or zone needs a new
   level; it still ignores intelligence confidence.
2. **A numeric risk score in 0..1 with a cut-off.** Pros: one number. Cons: ADR-029 already
   rejected an opaque score; a weighted sum lets a very sure order buy back an irreversible one,
   which is the trade the owner does not want to allow.
3. **A decision function over three named factors, with the level as a cap.** Each order gets
   `blast_radius`, `reversibility` and `intel_confidence`, each in a few named bands, computed
   before it is routed. The rule is a conjunction, so no factor can compensate for another.
   Pros: auditable (three words explain every decision), grounded in what the code already
   computes, deterministic. Cons: more escalations until the bands are calibrated; each order
   needs its evidence named.

## Decision

Option 3.

**The three factors**, computed by pure functions from data the bench already owns:

| Factor | Bands | Computed from |
|---|---|---|
| `blast_radius` | `low` · `medium` · `high` | the hosts `isolation_for(order, target)` cuts, read on the topology: `low` is at most one host whose role is neither `treasure` nor `users`; `high` is any order that cuts the treasure or the legitimate users' host, or more hosts than the high bound; `medium` is everything in between. An order with no target (a report) is `low`. |
| `reversibility` | `reversible` · `irreversible` | the orders catalogue: an order is reversible when a gated order undoes it and restores the prior state (`contain-*` and `isolate-zone` have `release-host` / `release-zone`; a release is undone by isolating again; a report changes nothing). `inscribe-doctrine` changes the durable playbook and is irreversible. An order the catalogue does not mark is irreversible by default. |
| `intel_confidence` | `firm` · `partial` | the observations the order cites as its basis, read on hq's fused picture (ADR-032, ADR-033, ARM-95): `firm` only when every cited observation is confirmed. An order that cites no observation, or cites one that is partial, a half flow, or disputed (ARM-104), is `partial`. |

**The rule**, deterministic:

- An order runs on autopilot **only if** its order level is below the level cap **and**
  `blast_radius` is `low` **and** it is `reversible` **and** `intel_confidence` is `firm`.
- Any other order escalates to the human général, exactly as an escalated order does today: it
  waits on hq's board and runs only once a human approves it (ADR-029, `may_run`).
- An **irreversible** order always escalates, whatever its level, radius or confidence.
- The **order level becomes a cap**. ADR-029's threshold survives as the first level that always
  needs a human (default `MANEUVER`). The level can only take autonomy away: a `CONTAIN` order may
  still escalate on its factors, and no factor ever lets a `MANEUVER` run alone.

**Every proposed order is recorded** with its three factors, its level, the decision
(`auto` · `escalated` · `approved` · `rejected`) and the decider, autopilot orders included, so
near misses can be reviewed. The record is written before the order is carried out; an autopilot
order whose record cannot be written does not run and is reported "non exécuté" (fail closed, as
ADR-031). This covers the général's orders only: the guard's and the defender's own reflexes stay
local and autonomous (ADR-011, ADR-012).

**The policy is data, and changing it is an order.** The level cap and the band bounds live in one
file owned by the command module. At run time a setting may only **tighten** the policy (escalate
more). Loosening it is a proposal of level `DOCTRINE`: drafted, recorded, and in force only once a
human approves it on hq's board, like any escalated order. A policy change that skips that path is
refused.

**The console shows the three factors** on every card of the approval desk, beside the level, so
the général approves what will actually happen and why it reached them.

## Consequences

- The decision follows the real risk: a containment that would cut the treasure or the users'
  host reaches a human; a weak picture raises the bar; an irreversible act never runs alone; and
  the record shows what ran alone and what would have.
- More orders escalate at first, notably every autopilot order whose planner cites no evidence.
  The terminal général's planner must name the observations behind each strategy item for an
  order to stay on autopilot. That is the intended direction, not a regression.
- `blast_radius` needs the topology at each decision; `isolation_for` already reads it, so the
  cost is a lookup, not a new dependency.
- The bands are fixed and legible. Learning them, or a continuous confidence score, stays a later
  question, as ADR-032 framed it.
- "Autonomy" already names the implant measure (`bench/autonomy.py`, ARM-91). The gate's function
  lives in the command module and is named for the decision, so the two never meet in code.
- Revisit when the guards receive orders over hq and the signed contract (ADR-004): the record
  and the policy then move server-side with the board, unchanged in shape.
