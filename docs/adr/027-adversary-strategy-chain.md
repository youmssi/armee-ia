# ADR-027: the adversary is a chain of strategies, simplest first

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-50 (first chain); the tree grows in later stories

## Context

The [vision §3](../vision/README.md) builds the adversary progressively: "commencer par les
cas les plus simples et courants... monter en difficulté... réutiliser ce qui précède...
L'adversaire devient un arbre de stratégies qui s'appuient les unes sur les autres. On
réutilise leurs étapes, y compris les messages d'erreur et le code, pour enchaîner : si
telle approche échoue (tel message), on passe à la suivante."

Today each scenario is a single fixed script (`recon.py`, `bruteforce.py`, `pivot.py`,
`valid_accounts.py`). They already reuse one another by import (the veteran's
`valid_accounts` reuses the pivot's `loot_and_bounce`), but nothing composes them into an
adaptive attempt that *reacts to failure* and escalates.

## Decision

Introduce a tiny, pure chain engine (`lab/attacker/chain.py`):

- a `Strategy(name, technique, attempt)` — `attempt(context)` returns a truthy result on
  success, a falsy one on failure;
- `run_chain(strategies, context)` tries them in order, stops at the first success, and
  returns `(winner, result, trace)` where `trace` lists each `(name, "success"|"failed")`.

The engine **records nothing itself**. Each strategy reuses an existing script, which logs
its own ground truth, so the escalation reads straight from the timeline: a failed
`initial_access` by one technique, then a successful one by the next. The "error message"
the vision speaks of is exactly this failure signal — a strategy returning falsy is the
cue to try the next.

The first chain (`lab/attacker/adaptive.py`, scenario R3b) is the simplest escalation:
**guess a weak password (T1110.001)**, and on failure **escalate to a leaked valid account
(T1078)**; either foothold then reuses the pivot's tail to loot and bounce to the treasure.

## Consequences

- The engine is pure and lab-agnostic, so it is unit-tested directly and the real scripts
  are exercised end-to-end over sockets without a container engine. A live capture (the
  console replay of the escalation on the terrain) is a later brick, when the scenario runs
  on the lab.
- The chain is ordered simplest-first by construction; richer branching (several fallbacks,
  a strategy chosen from the *specific* failure, not just any failure) extends `run_chain`
  or wraps it, without changing the recorded-ground-truth contract.
- Reuse is load-bearing: a new strategy is expected to compose existing steps
  (`guess`, `loot_and_bounce`, a leaked-credential login) rather than reimplement them.
