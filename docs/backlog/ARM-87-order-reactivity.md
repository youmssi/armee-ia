### ARM-87 — reactivity: how fast an order of the général is in force on the guards (Arc C, measure 1)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-85 (orders reach the guards), ARM-86 (registry), ADR-031 — merged  ·
**Size:** S

#### Why

Arc C asks for a reactivity measure: the latency from an order to its action. Since ARM-85 the
général's orders reach the guards, so the army can now measure, on real guards, how long an order
takes to be in force.

#### Decision

The owner chose (2026-12-31) to measure reactivity from the général's order to the guard's packet
filter, rather than on the attacker side, because it is measurable now on real guards. The
attacker-side reading stays open for a later story on the real terrain.

- The général stamps each order it writes (`issued_at` in `command.json`).
- Each guard reads the stamp before it reconciles and, once the rules in force include that order,
  writes one `order_enforced` line to its own report file (`GUARD_EVENTS_FILE`) with
  `reaction_s = enforced_at - issued_at`.
- The order is in force everywhere once its slowest guard has it: the reactivity is the slowest
  reaction. It is graded with the existing `decay` grade (ARM-67): 1.0 at an instant, 0.5 at
  `GENERAL_REACTIVITY_BUDGET_S`.
- After each turn the terminal waits `GENERAL_GUARD_WAIT_S`, then prints each guard's reaction and
  the grade, or that no guard confirmed.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `command.json` | sources, hosts | sources, hosts, `issued_at` |
| guard | enforces, silent | also reports each général's order it enforced, once |
| terminal | report | report + "Gardes : db 0,03 s, ws1 0,03 s — réactivité 0,97" |
| real compose | guards mount `/control` only | also `/events`, writing `guard-<host>.jsonl` |

#### Acceptance criteria

- [x] Each order written carries its issue time.
- [x] A guard reports a new order once, with its reaction time, and never an order written after
  the reconcile it reports (stamp read first).
- [x] Reactivity is the slowest guard on this order; older orders and other telemetry are ignored;
  a stamp the guard wrote back with drifted float digits still matches.
- [x] Graded on speed with the `decay` grade; no report means no reactivity.
- [x] The terminal prints the guards' reactions and the grade, or "aucun garde n'a confirmé".

#### Checks and proof

- `ruff check`, `ruff format --check`, `pytest` (274); `cargo fmt --check`, `cargo clippy -D
  warnings`, `cargo test` (19 guard tests); `lab/real/compose.yaml` regenerated.
- Real guards with real nftables, each in its own network namespace, the général run against a
  real hq: an approved zone isolation was in force on db and ws1 in 0.031 s (grade 0.97 at a 1 s
  budget). The first proof run caught a real bug: the guard writes the stamp back with drifted
  float digits, so an exact match failed; fixed with a 10 µs tolerance and a test.
- Not run: the full docker real terrain (its images cannot be built in this environment).

#### Out of scope

- A defence capability for reactivity in the registry: it needs a bench scenario in which the
  général gives orders, so the measure can be captured in a run.
- Attacker-side reactivity.
