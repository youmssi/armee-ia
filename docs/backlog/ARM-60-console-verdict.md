### ARM-60 — the général reads the verdict: a run's outcome in the command view

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-56 (the command view), ARM-59 (outcome through hq)  ·  **Size:** S  ·
**Theme:** [vision §1](../vision/README.md) — the command hierarchy; the général judges outcomes

#### Why

ARM-59 carried each run's outcome measures onto hq's `/summary`. The command view (ARM-56) still
only drew the event breakdown — the shape of the fight, not its verdict. A commander opens the
panel to learn *did we hold the crown jewels, did we see the intruder, did we contain the move*.
This puts that verdict at the top of the view, where it belongs.

#### What

- **A verdict row** in `RunRollup`, above the event bars, built from the summary's `measures`.
  Three binary reads, each judged from the defender's side and coloured green (held) or red
  (lost): `treasure_intact` → *Trésor tenu / Trésor pris*, `detected` → *Intrus repéré / Passé
  inaperçu*, `isolated_before_move` → *Isolé à temps / Rebond libre*. Only measures the run
  carries are shown; a run with none keeps the panel verdict-free.
- `live.ts` `RunSummary` gains the optional `measures` field (mirrors ARM-59's hq payload).
- **Lint hygiene (in-passing):** the live hooks reset state synchronously inside the polling
  effect, which the `react-hooks/set-state-in-effect` rule the console's eslint enforces as an
  error — the console lint job was red. `useHqSummary` now *derives* the inactive (nothing
  selected) result instead of setting it in the effect, so the job is green again.

#### Behaviour (proven live on the R3b-adaptive capture, defense none)

The command view opens with: 🟢 **Trésor tenu** · 🔴 **Passé inaperçu** · 🔴 **Rebond libre** —
the honest read of R3b with no army: network segmentation held the treasure, but nothing saw or
contained the ws1 intrusion. The event bars (auth_fail 113, …) sit below.

#### Acceptance

- `RunRollup.test.tsx::renders the général's verdict from the run's outcome measures` — asserts
  the good/bad state and the French labels, and that a non-verdict measure (`false_alert_rate`)
  is not shown. `vitest` 44 → 45, `tsc` clean, `eslint` clean (was 1 error).
- Real proof: emit the R3b episode to hq, open the console command view, read the verdict.
  Screenshot archived.

#### Scope / not yet

- No new ADR: extends ARM-55/56/59.
- A fleet-wide outcome tally (how many of the battlefield's runs held the treasure) is the next
  brick, building on the per-run verdict and hq's `/summary` fleet roll-up (ARM-57).
