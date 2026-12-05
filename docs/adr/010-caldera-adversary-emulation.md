# ADR-010: MITRE Caldera drives the real-terrain adversary

- **Status:** accepted
- **Date:** 2026-12-05
- **Story:** ARM-8b (the real terrain itself lands in ARM-8; Caldera follows on it)

## Context

Our attacker levels so far (recruit, veteran, AI adversary) run our own scripts.
They are good for a fast, deterministic gate, but an enterprise-grade defence must
be measured against the industry standard for adversary emulation, mapped to real
MITRE ATT&CK techniques. [MITRE Caldera](https://github.com/mitre/caldera) is that
standard: a server that plans operations from an ability catalogue and drives real
agents on the hosts. It is heavy (its own server, a large image, a build that
pulls from the network) and is not suitable for a per-pull-request gate.

## Options considered

1. **Reference Caldera's ability list, keep writing our own scripts.** Light and
   CI-friendly, but it is our emulation of Caldera, not Caldera: the ATT&CK
   coverage is only as honest as our transcription.
2. **A full Caldera server driving real `sandcat` agents on the real terrain, as a
   first-class attacker level.**
3. **Do nothing** — stay on our own scripts, and claim no standard coverage.

## Decision

Option 2, built on the real Linux terrain of ADR-009.

- A Caldera server runs on an isolated bench-side network; `sandcat` agents run on
  the real-terrain hosts and beacon back to it. Operations are chosen from pinned
  adversary profiles so a run is reproducible.
- Caldera is a new attacker **level** in the doctrine's weighting, exercised by new
  release-only scenarios. Like the AI adversary (ADR-008), it is `release_only`: it
  stays out of the CI smoke and runs before a release. The synthetic-lab gate never
  starts it.
- Each Caldera operation is reduced to the bench's existing ground-truth and
  telemetry shape (steps with their ATT&CK technique id, host events), so the
  metrics, scoreboard and regression gate need no special case.
- The Caldera server, its image and its agent are pinned by version and digest and
  fetched by a setup step, never vendored into the repository. It is confined to
  the lab's internal networks; it never reaches a real network.
- The pre-built Caldera image is treated as untrusted input: it is pinned, run with
  no outbound access, and only ever points at lab hosts.

## Consequences

- A real-terrain baseline carries genuine, standard ATT&CK coverage, not our
  paraphrase of it.
- The release benchmark grows a heavy, network-dependent step; it is isolated from
  the fast gate so pull requests are unaffected.
- We track Caldera's version and the adversary profiles we pin; an upgrade is a
  deliberate, reviewed change with a fresh baseline.
- Revisit when a lighter reproducible emulation (for example, Atomic Red Team
  runners) covers the same techniques at a fraction of the weight.
