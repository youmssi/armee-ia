# ADR-009: A real Linux terrain beside the synthetic lab

- **Status:** accepted
- **Date:** 2026-12-05
- **Story:** ARM-8

## Context

The lab of ARM-2…6 is made of stdlib Python services that imitate a login, a
database and a scan. It is fast and deterministic, which is exactly what the CI
gate and the doctrine score need. But it proves nothing about the real product:
the guard (ARM-7) must read real kernel and service telemetry (`auth.log`,
journald, process and socket tables), real intrusions use real SSH and real
tools, and an enterprise buyer will not trust a number measured against a toy.
We need a terrain that behaves like a customer's network, without throwing away
the regression harness that keeps every pull request honest.

## Options considered

1. **Keep only the synthetic lab.** Fast and reproducible, but the agents would
   be built against signals that do not exist in production; the first real
   deployment would be the first real test.
2. **Replace the synthetic lab with real Linux.** Most faithful, but a single
   heavy terrain for every check: minutes per run, flaky in CI, and it discards
   the millisecond regression gate that caught broken rules in ARM-2…6.
3. **A real Linux terrain beside the synthetic lab, each with a clear job.**

## Decision

Option 3. The two terrains are tiers of one test pyramid, not rivals.

- **Synthetic lab (existing):** the fast correctness gate. It runs on every pull
  request in the CI smoke, scores the doctrine, and stays in milliseconds. It is
  a test harness, not a claim about production.
- **Real Linux terrain (new):** the effectiveness benchmark. Real base images
  (a small, pinned Linux), a real OpenSSH server, a real database, and real logs.
  Hosts, zones and roles come from the same single source, `topology.json`, so one
  inventory describes both terrains. It is selected by a terrain profile, runs in
  the release benchmark and in guard development, and stays out of the CI smoke.
- The bench's measures, scoreboard and regression gate are unchanged: a run on the
  real terrain produces the same measures, compared only against a real-terrain
  baseline (the shared-scenario rule of ARM-2 already forbids mixing terrains).
- Everything stays inside the isolated, internet-free networks of ADR-003, Docker
  or Podman, no engine-specific option.

## Consequences

- The agents are built and measured against the same signals a production guard
  reads; a real-terrain baseline is an enterprise-credible number.
- CI stays fast: the heavy terrain never gates a pull request.
- We carry two terrains. The topology is shared, but services exist twice (a toy
  and a real implementation of each role); the cost is accepted for the speed of
  the gate and the realism of the benchmark.
- Revisit when a managed or cloud terrain (real VMs, Windows hosts) is needed, or
  when the real terrain is cheap enough to fold the synthetic one into it.
