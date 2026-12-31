# ADR-030: the terminal général — the command loop of Arc B, in a terminal

- **Status:** accepted
- **Date:** 2026-12-31
- **Story:** ARM-84

## Context

Arc B gave the général a governed command path: the autonomy gate (ADR-029, ARM-75), hq's board
with server-side approve/reject (ARM-82), and the console's buttons (ARM-83). The AI drafting a
strategy *on the général's request* was still missing: the board only showed proposals the bench
inferred from past captures. The command-line tool is batch (`python -m bench <subcommand>`, one
action then exit). The owner wants to command the defence from a terminal the way a coding agent
is driven: state a goal, read the plan, approve what matters.

## Options considered

1. **An interactive subcommand over the existing gate and hq** — a REPL in `bench/`; the model only
   names orders from a catalogue, the gate routes them, escalated orders go to hq's board and wait
   for a yes or no. Pros: reuses every governance rule as is; terminal and console share one queue.
   Cons: needs one additive hq route to append a single proposal.
2. **A separate terminal client in Go (Bubble Tea) or Rust (Ratatui)** — Pros: a polished
   full-screen UI. Cons: the gate and the order levels live in Python; a second client would copy
   the routing rule into a second language (one source of truth broken).
3. **A general-purpose agent with shell access** — Cons: bypasses the gate and the catalogue, and
   loses determinism. Rejected.
4. **Approve locally in the terminal, without hq** — Cons: two records of who decided; the console
   would not see the terminal's decisions. Rejected.

## Decision

Option 1: `python -m bench general` (`bench/general.py`).

- **Orders come from a catalogue.** `bench/orders.yaml` lists every order the général may give, each
  at its order level. It is the single source of those levels: the console board
  (`command_board.py`) reads it too. The planner receives the objective and the catalogue and
  answers order ids. It never labels a level, never sees hq, and anything it names outside the
  catalogue is dropped and reported.
- **The gate routes, unchanged.** Below the threshold an order runs on autopilot; at or above it,
  it is appended to hq's board (`POST /v1/command/proposals`) and the terminal asks `[o/N]`. Only an
  explicit yes approves; anything else, an empty line or a closed input included, rejects.
- **One queue.** The proposal is the same one the console's desk shows. If the console decides it
  while the prompt waits, the console's decision stands and the terminal reports it.
- **Fail closed.** If hq cannot be reached or refuses, an escalated order does not run. An autopilot
  order still runs (the edge reflexes never wait for the général) and the report says it was not
  recorded.
- **hq owns the lifecycle.** An appended proposal never arrives decided: hq forces an escalated one
  to `pending` with no approver, an autopilot one to `done`. The terminal refuses to start as a
  machine id, and hq refuses machine approvers anyway.
- **Deterministic offline.** `--plan a,b,c` replaces the model with a fixed strategy; the tests use a
  scripted planner, a scripted operator and an in-memory board.

## Consequences

- The général can now ask for a strategy and decide it from the terminal or the console, with one
  record in hq.
- "Runs" means the order is recorded as executed on hq's board. Sending an approved order to the
  guards on the terrain is a later story.
- hq still trusts the route the bench computed, as it does for the seeded board. If hq gets clients
  other than the bench, routing moves server-side in its own story.
- A richer display (Rich tables and colours, then a full-screen Textual view) can be added on top
  of `format_report` and `repl` without touching the loop.
