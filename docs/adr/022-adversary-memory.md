# ADR-022: The adversary remembers — field notes carried between episodes

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-21

## Context

The vision is an adversary that grows from simple to complex by **reuse**: it carries steps,
errors and code from earlier attempts into the next, so the attack gets sharper over time and the
defence has to work harder to keep up. Today the reasoning adversary (`ai_agent.run_episode`,
ADR-008) starts every episode cold — the same system prompt, the same first message, no trace of
what it already learned. Each run rediscovers the terrain from scratch, so the measurement never
sees an attacker that improves.

This is the first brick of that reuse. It needs to be real (in the actual loop), honest (proven
without pretending we have an LLM in CI, which we do not — the AI adversary is release-only), and
small enough to stand on its own.

## Options considered

1. **Field notes distilled from the transcript, carried as a briefing (chosen).** After an
   episode, a pure function reads the message list the loop already keeps and distils it into
   *what worked* and *what was refused* (`memory.field_notes`). The next episode is handed those
   notes as a short briefing prepended to its context, so it reuses what worked and skips the dead
   ends. Pure and transport-free, so it is unit-tested with a scripted model and no container; the
   reuse itself is proven by a second episode reaching the treasure in fewer steps.
2. **Replay the full prior transcript into the next context.** Faithful but unbounded: context
   grows every run, cost and confusion with it, and the model must re-derive the lesson each time
   instead of being told it.
3. **A learned policy / fine-tune.** Far too heavy for where the project is; nothing yet needs it,
   and it would move the adversary off the inspectable, file-first design.
4. **Hand-code the "smarter" attack as a new script.** That is not reuse — it is a human writing
   the next level. The point is that the adversary itself carries the lesson.

## Decision

The adversary keeps **field notes**: a pure distillation of an episode's transcript into
`{worked, refused}`, each a concrete move (`login ws2 as dave`, `scan ws1:22 — port closed`),
de-duplicated and read from the toolkit's own result vocabulary. `run_episode` accepts
`prior_notes` and, when given, prepends a one-line briefing ("reuse what worked; do not repeat what
was refused"); it returns the notes this run produced, to feed the next. The bench wiring
(`run_ai_episode`) passes them through, so consecutive AI episodes compound.

The mechanism lives in the real loop and is proven deterministically (a briefed run skips the dead
end and wins in fewer steps). The live LLM improvement across runs is release-only, like the rest
of the AI adversary — the memory it rides on is what ships and is tested here.

## Consequences

- The adversary can now improve across episodes: the foundation of the strategy tree
  (recruit → veteran → AI) that reuses prior results.
- Notes are plain, inspectable text, not a black box — they can be read, logged, and later shown
  in the console alongside the run that produced them.
- Next: persist notes between bench runs so a release campaign compounds across reps; surface the
  briefing in the episode so the console can show *what the attacker remembered*; let notes carry
  discovered facts (credentials, reachable hosts), not only move outcomes.
