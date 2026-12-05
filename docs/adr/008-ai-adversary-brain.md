# ADR-008: The AI adversary reasons through an OpenAI-compatible endpoint

- **Status:** accepted
- **Date:** 2026-12-05
- **Story:** ARM-4

## Context

The hardest bench level (weight 0.5) is an attacker that reasons and adapts. We
need its "brain" to be realistic, swappable and safe to run inside the isolated
lab, where nothing may reach the internet.

## Options considered

1. **A hard-coded adaptive planner, no model.** Free and reproducible, but not a
   faithful stand-in for an LLM-driven attacker: it can only adapt in the ways we
   anticipated.
2. **One vendor's SDK baked into the code.** Realistic, but ties the bench to one
   provider and one billing account, and makes a local model awkward.
3. **An agent loop that calls any OpenAI-compatible chat endpoint, chosen by
   configuration.**

## Decision

Option 3.

- The agent loop runs on the bench host (not inside a lab container). The endpoint
  URL and model name are settings; the API key comes from the environment's secret
  store and is never committed. A hosted provider and a local server (Ollama, vLLM)
  are the same code.
- The model's only actions are the lab's existing commands, exposed as a small
  fixed set of tools (scan, login, read file, relay). It receives no shell, no raw
  socket and no internet. Every action passes the lab-only guard before it runs, so
  a model that asks for an outside address is refused.
- Every episode is bounded by a maximum number of steps, a maximum number of model
  calls and a wall-clock timeout, each a setting.
- Because a hosted model costs money and varies between runs, the AI level is left
  out of the CI smoke run and executed before a release. The loop is covered in
  tests by a scripted fake model, so no test makes a network call.

## Consequences

- Trying another model is a config change, not a code change.
- The bench host, not a lab container, is the one place allowed to reach the model
  endpoint; the lab networks stay internal.
- A later story records the real AI baselines once a model is chosen, and another
  improves a defender against this level.
