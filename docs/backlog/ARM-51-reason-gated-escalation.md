### ARM-51 — the chain escalates on the specific failure, not just any failure

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-50 (the strategy chain)  ·  **Size:** S  ·
**Theme:** [vision §3](../vision/README.md) — réutiliser les messages d'erreur

#### Why

ARM-50 chained strategies simplest-first, but a failure was a failure: the next strategy ran
whatever went wrong. The vision is sharper — "si telle approche échoue (**tel message**), on
passe à la suivante": the next move is chosen from *how* the previous one failed, reusing its
error signal.

#### What

- `chain.Failure(reason)` — a falsy result a strategy returns on failure, carrying the reason
  (the "message d'erreur"). Returning `None` still means "failed, reason unspecified".
- `Strategy(..., when=lambda last_reason: ...)` — an optional guard. `run_chain` passes it the
  previous strategy's failure reason and skips the strategy when it declines, recording
  `"skipped"` in the trace. The contract is unchanged for strategies that set no guard.
- `adaptive.py`: guessing now fails with the reason `no_weak_password`, and the leaked-account
  escalation is gated on a credential failure — it is the answer to "no password worked", not
  to a transport failure, which would call for a different branch.

#### Behaviour

- The same failing guess leads to a different next move by reason: a `no_weak_password`
  failure escalates to the leaked account; an `unreachable` failure would route elsewhere (a
  reach strategy), the credential move being skipped.

#### Acceptance

- Engine tests: a strategy is skipped when its `when` rejects the reason and run when it
  accepts; `Failure` is falsy and carries its reason. The end-to-end adaptive run still
  reaches the treasure via the reason-gated leaked account. `pytest`, `ruff` clean.
- Real proof: the engine selecting a different winner for `no_weak_password` vs `unreachable`
  (captured in the PR).

#### Scope / not yet

- Reasons are produced where the script already distinguishes them; teaching `guess` to tell
  an unreachable host from an exhausted wordlist (so the reach branch fires for real on the
  terrain) is a later brick, alongside the live capture.

#### Next

- Give `guess` distinct failure reasons and add the reach/alternate-host strategy, then
  capture the branching chain as an episode for the console.
