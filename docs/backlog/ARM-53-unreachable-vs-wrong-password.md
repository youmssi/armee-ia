### ARM-53 — the adversary tells an unreachable host from a wrong password

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-50 (the chain), ARM-51 (reason-gated escalation)  ·  **Size:** S  ·
**Theme:** [vision §3](../vision/README.md) — the adversary tree, built by real failure messages

#### Why

ARM-51 gated the leaked-account escalation on the *reason* a guess failed, but the script
only ever produced one reason — `no_weak_password` — even when the real problem was that no
host answered. Flinging a stolen credential at a terrain that is not responding is wasted
motion, and mislabelling "nothing answered" as "wrong password" is dishonest. The vision
builds the adversary tree from the *actual* failure messages; this makes the first branch
real.

#### What

- `bruteforce.guess_outcome(rng, hosts)` returns a `GuessOutcome(found, any_reachable)`:
  the credentials (or `None`) **and** whether any host answered. `guess` keeps its old
  signature (`found` only) so `pivot` and `valid_accounts` are untouched.
- `adaptive.by_guessing` maps the two failures apart: a host answered but no wordlist entry
  worked → `no_weak_password`; no host answered at all → `unreachable` (new `UNREACHABLE`).
- The leaked-account strategy's `when` guard already fires only on a *credential* failure
  (`{None, no_weak_password}`), so `unreachable` now correctly **skips** it: the chain does
  not retry credentials against a host that is dark — that calls for a reach branch, not a
  retry.

#### Behaviour

- Reachable host, no weak password → guessing fails `no_weak_password` → leaked account **wins**.
- Unreachable terrain → guessing fails `unreachable` → leaked account **skipped**, no breach.

#### Acceptance

- `tests/test_chain.py` proves the unreachable branch over real sockets (a closed port):
  `trace == [("guessing","failed"), ("valid-account","skipped")]`, no breach, no T1078 in the
  ground truth. The existing reachable-but-no-password and weak-password tests still pass.
  `pytest` 189 -> 190, `ruff` clean.
- Real proof: the two branches printed — `valid-account` wins when reachable, is skipped when
  unreachable.

#### Scope / not yet

- No ADR: this fills in a branch ADR-027 already anticipated ("a transport failure would call
  for a different branch").
- The reach branch itself — a strategy that *acts* on `unreachable` (wake/alternate host) —
  is the next brick, once the lab offers an alternate route to reach for.
