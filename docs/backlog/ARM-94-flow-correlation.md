### ARM-94 — the patrol hears both ends of a flow, hq correlates them (Arc D, step 2)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-93 (confidence tagging), ADR-014 (the patrol), ADR-028, ADR-032, ADR-033  ·
**Size:** M  ·  **Theme:** correlation — two units that each saw one half of a flow

#### Why

ADR-032 held a late fragment as partial until a partner confirms it. The partner is the other end
of the same observation. The patrol runs on every workstation, so two hosts naturally see the two
halves of a connection between them — but the patrol only reported a call home, so an in-lab flow
was seen by neither report. The owner chose to extend the patrol to hear both ends.

#### What

- **agents/patrol** (Rust) — a connection whose remote is an assigned lab address is an in-lab
  flow; the patrol reports `flow host=<h> local=<ip:port> remote=<ip:port>`, deduplicated by the
  connection's endpoints, beside the `beacon` it already prints for calls home (ADR-033). The
  socket row now carries the local port too. Pure parse and classification unit-tested.
- **bench/realterrain.py** — the reader turns a `flow` line into a `flow` event, attributed to the
  watched host.
- **bench/fusion.py** — `correlate` joins the legs that share an endpoint pair: a flow seen by two
  hosts is one *confirmed* exchange, a flow seen by one is a *half*. `bench correlate` renders it.

#### Behaviour (the committed real capture, two patrols)

A held `ws2 -> ws1` connection: ws2's patrol reported `local=10.66.2.22:49264 remote=10.66.2.21:2222`,
ws1's patrol the mirror. hq joined them into one exchange, confirmed from both ends. `bench correlate`
→ `1 flux, 1 confirmés des deux bouts, 0 à une seule moitié`.

#### Acceptance

- [x] Red-first: the patrol reports a lab flow and not a call home, deduplicated (Rust tests);
  the reader parses the flow line; `correlate` makes one confirmed exchange from two halves and a
  half from one (`tests/test_fusion_correlate.py`).
- [x] Grounded: two real patrols' flow events, captured live, join into one confirmed exchange.
- [x] `cargo fmt --check` + `cargo clippy -D warnings` + `cargo test`; `ruff` + `pytest` clean.

#### Scope / not yet

- **Raise a partial carried fragment to confirmed** when a correlated partner confirms it (joining
  ARM-93's journal fragments with these flows) — the next Arc D step.
- Surfacing the correlated picture on the console / hq — a follow-up.
- The patrol now reports every in-lab connection; a quieter policy (only flows of interest) is a
  later refinement.
