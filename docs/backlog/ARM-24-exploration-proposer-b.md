### ARM-24 — Exploration proposer (b): plan search through the catalogue's prerequisites

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-22 (catalogue + gate), ARM-23 (engine, proposer a)  ·  **Size:** M

#### Why

Proposer (a) searches a method's *parameters*. Many attacks are not one method but a *chain* — scan,
then login, then loot the token, then pivot to the treasure. The order matters: loot before pivot,
not after. This is the second proposer: **(b) plan search**, which discovers the ordering, still
deterministic and model-free.

#### Decision ([ADR-024](../adr/024-exploration-engine.md))

A candidate is now an **ordered plan** — a sequence of methods — and it only works when it respects
the catalogue's `requires` (ARM-22). The proposer walks the orderings of the methods needed to
reach an objective; the terrain rewards the ordering whose every method has its prerequisites met
earlier in the plan. The engine *discovers* the chain rather than being told it. The shared search
loop (best across explore seeds → multi-seed gate) is factored out and reused by both proposers.

#### Behaviour

- `python -m bench plan` searches the orderings that reach the objective (read the database
  records) and discovers a valid chain — `T1090.001 -> T1552.001 -> T1213` — which the gate
  promotes; an ordering that puts exfiltration before its prerequisites is rejected.
- `required_methods`, `plan_candidates`, `plan_reaches` are pure and tied to the catalogue's
  prerequisite graph.

#### Acceptance

- Plan search discovers a chain that respects prerequisites and the gate promotes it; a plan that
  breaks the order does not reach the goal; an impossible goal is refused. Pure, unit-tested.
- Both proposers share one search loop and one gate. ruff + full pytest green.

#### Next

- Proposer **(c) LLM/Ollama** as a third candidate source into the same loop.
- Promote for real: run the survivor on the **real terrain** and render it as a catalogue entry in
  a reviewed PR (ADR-024's graduation).
