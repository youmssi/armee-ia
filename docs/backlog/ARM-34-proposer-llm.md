### ARM-34 — Proposer (c): the elite's LLM reasoning

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-23/24 (exploration engine)  ·  **Size:** M

#### Why

The exploration engine was built for three proposers ([ADR-024](../adr/024-exploration-engine.md));
(a) parameter search and (b) plan search landed deterministically. (c) is the reasoning tier — an
LLM proposes candidates, the *same* measured gate decides. This is where the thinking agent sits:
the elite commando of the hierarchy.

#### Decision

`bench/proposer_llm.py` holds `LLMProposer`, driven by an injected `client` callable (prompt → text).
The default client talks to a **local** OpenAI-compatible endpoint (Ollama, `localhost:11434`), so
the prompt never leaves the machine and the engine never depends on a specific model. The tests
inject a fake client, so CI needs no model at all. `bench elite` wires the proposer into the same
synthetic login terrain and multi-seed gate as proposer (a): the elite proposes, the gate promotes
only what survives.

#### Behaviour

- `bench elite --fake` (offline, deterministic): proposes a canned list, the gate discovers
  `hunter2` and promotes it.
- `bench elite --model qwen2.5:0.5b` (real local model via Ollama): the 0.5B model proposes
  `['hunter2', 'admin123', 'password123', 'hunter123']`; the gate validates `hunter2` across three
  seeds and promotes it. A weaker proposal is refused by the gate — the elite proposes, the
  measurement decides.

#### Acceptance

- `parse_candidates` (JSON array, fenced JSON, numbered list, dedup, limit), `build_prompt` and the
  injected-client path are unit-tested with no network. `bench elite --fake` promotes. ruff + full
  pytest green. Real run captured against a local Ollama model.

#### Next

- Let the elite propose *plans* (proposer c over the catalogue), and feed a closed gap (ARM-28) to
  the LLM. Surface the elite in the console.
