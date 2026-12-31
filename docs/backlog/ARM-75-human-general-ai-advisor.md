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
  logged; every decision carries its report and its approver.
- Deterministic: no action is taken on the AI's say-so above the threshold. Visual proof in the
  console.
- Lead story ADR for the threshold's granularity; gates green.

#### Scope / not yet

- The AI drafts and advises; it does not approve or merge. The threshold model's exact levels are
  decided in the lead story.
