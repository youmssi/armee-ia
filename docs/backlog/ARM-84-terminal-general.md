### ARM-84 — the terminal général: state an objective, approve the escalated orders at the prompt (Arc B)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-75 (gate), ARM-82 (hq board), ARM-83 (console buttons), ADR-029 — merged  ·
**Size:** M

#### Why

Arc B made the général's board governable, but the AI only drafted proposals from past captures.
The owner wants to command from a terminal: give an objective, see the strategy, let the reflexes
run and decide the rest, like a coding agent but for the defence.

#### Decision

[ADR-030](../adr/030-terminal-general.md): an interactive subcommand over the existing gate and hq.
The model only names orders from `bench/orders.yaml`; the gate routes; escalated orders wait on
hq's board for a yes or no.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `python -m bench general` | — | a prompt: objective → strategy → autopilot or `[o/N]` per order → report |
| hq `POST /v1/command/proposals` | — | appends one proposal with a fresh id; never arrives decided |
| console desk | shows bench-inferred proposals | also shows the terminal's orders; a click there settles a pending prompt |
| `command_board.py` | levels written inline | levels and labels read from `orders.yaml` |

#### Acceptance criteria

- [x] Orders below the threshold run without a prompt (`test_orders_below_the_threshold_run_without_asking`).
- [x] An escalated order waits for the operator and runs only on yes; anything else rejects
  (`test_an_escalated_order_waits_for_the_operator_and_runs_on_yes`, `test_anything_but_yes_rejects…`).
- [x] The level comes from the catalogue, never from the planner; the planner sees only the
  objective and the catalogue (`test_the_level_comes_from_the_catalogue…`, `test_the_planner_sees…`).
- [x] An order outside the catalogue is dropped and reported, never sent to hq.
- [x] Fail closed: hq unreachable or refusing → the escalated order does not run; a reflex still runs
  and the report says it was not recorded.
- [x] A decision taken in the console while the prompt waits wins (`test_a_decision_taken_in_the_console…`).
- [x] The terminal refuses to act as a machine id (`ai`, `engine`, `autopilot`, empty).
- [x] A closed input at the prompt is a no; a scripted turn is deterministic.
- [x] hq: an appended proposal gets a fresh id beside the seed, cannot arrive decided, needs a
  known route (`hq/command_test.go`, `hq/server_test.go`).
- [x] The model planner asks for catalogue ids and keeps their order; a plain question sends no
  tools to the endpoint.

#### Checks and proof

- `ruff check`, `ruff format --check`, `pytest` (248) and `go vet` / `go test ./...` green.
- Console snapshot regenerated: unchanged (the board's labels and levels are the same).
- End to end against a real hq: an objective with `contain-foothold, isolate-zone,
  inscribe-doctrine`. The containment ran on autopilot (`t1 done`); the zone was approved at the
  prompt (`t2 approved general-vincent`); while the doctrine prompt waited, the console's approve
  call decided it (`t3 approved general-console`), and the terminal reported "décidé dans la
  console". Board after: awaiting 0. With hq stopped, the escalated order was reported "non
  exécuté".

#### Out of scope

- Sending an approved order to the guards on the terrain (the order is recorded on hq's board).
- A richer terminal display (Rich, then Textual): pending the owner's choice.
- Per-user authentication of the operator name.
