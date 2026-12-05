### ARM-4 — AI-adversary level: an attacker that reasons and adapts

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-3 (merged)  ·  **Size:** L

#### Why

The veteran attacker follows a fixed plan. A real adversary now reasons: it reads
what worked, notices when a move is blocked, and changes tactics. This is the
level the doctrine weights the heaviest (0.5). The bench needs it to judge an
agent against the threat it is really meant to stop.

#### Decision

- The agent's reasoning runs on the bench host and calls any OpenAI-compatible
  chat endpoint; the model and endpoint are settings in `.env`, never code
  (ADR-008). Decided 2026-12-05.
- Its only actions are the lab's existing commands (scan, login, read a file,
  relay), exposed to the model as a small fixed set of tools. The model never
  gets a shell, a network socket or the internet; every action still passes the
  lab-only guard (`10.66.0.0/16`).
- The run is bounded: a maximum number of steps and model calls per episode, and
  a wall-clock timeout, so a confused model cannot loop forever.
- Because a hosted model costs money and its output varies, the AI level is **not**
  in the CI smoke run. It is run before a release. The agent loop is tested with a
  scripted fake model, so the code is covered without any network call.
- Which model runs the real baselines is left open; the baselines are recorded
  once a model is chosen (`results/v2-*`).

#### Behaviour

| Where | Before | After |
|---|---|---|
| `lab/attacker/` | recruit + veteran scripts | + an LLM agent driving the same actions |
| `.env.example` | lab + defender settings | + endpoint, model, step/call/time limits (no key) |
| Secrets | none | API key via the environment's secret store, never committed |
| Bench | recruit + veteran | `--level ai` available; excluded from the smoke run |

#### Acceptance criteria

- [ ] The agent exposes exactly the lab actions as tools; any target outside the
      lab network is refused before the action runs, even if the model asks for it.
- [ ] Each tool call and model message is written to the ground truth with its
      ATT&CK technique, so a run can be read back step by step.
- [ ] An episode stops at the step limit, the model-call limit or the timeout, and
      records why it stopped.
- [ ] A missing endpoint, model or API key stops the AI level at once with a clear
      message; the recruit and veteran levels still run without any of them.
- [ ] With the scripted fake model, the full agent loop is exercised in tests with
      no network call, including a blocked action it must route around.
- [ ] The AI level is absent from the CI smoke run and documented as release-only.

#### Out of scope

- Recording the real AI baselines (done once a model is chosen).
- Improving any defender against the AI adversary (a later story).
- MITRE Caldera and real hosts (ARM-8).
