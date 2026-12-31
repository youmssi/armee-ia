### ARM-75 — a human général assisted by the AI, with autonomy gating

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-51 (reason-gated escalation), ARM-55 (per-run roll-up), ADR-028  ·
**Size:** L (arc)  ·
**Theme:** human-on-the-loop command — the AI advises and drafts, a human decides

#### Why

Today the "thinking head" is implicit. The owner wants the AI to **assist** — refine and present
strategies on request — while a **human général validates**: approve a strategy or not, go to action
or not. Autopilot up to an order level; above it, the human intervenes. Deterministic and auditable.

#### What (arc)

- a **strategy proposal** object the AI drafts *on the général's request*, with state
  `pending / approved / rejected`;
- an **autonomy threshold** (an "order level"): below it the engine runs on autopilot; at or above
  it, the action **escalates to the human** and blocks until approved — the same reason-gated pattern
  as ARM-51, applied to command;
- a **detailed after-action report** per decision (building on hq's roll-up), so the général
  evaluates possibilities with the full record;
- a console surface where the général reviews, approves, rejects, and sets the threshold.

#### Acceptance

- Red-first: an action above the threshold does not run until approved; below it, it runs and is
  logged; every decision carries its approver.
- Deterministic: no action is taken on the AI's say-so above the threshold.
- Lead story ADR for the threshold's granularity; gates green.

#### Delivered (lead story — the governance backbone)

- **ADR-029** resolves the open question: an **order-level** scale grounded in the army's
  hierarchy (`OBSERVE < CONTAIN < MANEUVER < DOCTRINE`), with the **autonomy threshold** the first
  level that needs a human (default `MANEUVER`).
- **`bench/command.py`** — `route`, `draft`, `may_run`, `approve`, `reject`: a pure, deterministic
  gate. A drafted proposal starts `pending`; an escalated action runs only once a **human**
  approves (the machine ids `engine`/`ai`/`autopilot` are refused — the AI never approves its own
  draft); the threshold is a parameter. Red-first in `tests/test_command.py`.

#### Scope / not yet (follow-ups)

- Wire the gate to **hq's roll-up** so each escalated decision carries its after-action report.
- A **console surface** where the général reviews, approves, rejects, and sets the threshold, with
  visual proof.
- The AI drafts and advises; it does not approve or merge.
