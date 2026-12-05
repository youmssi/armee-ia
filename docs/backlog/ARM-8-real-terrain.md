### ARM-8 — Real Linux terrain and MITRE Caldera in the lab

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-2 (merged), ARM-6 (merged)  ·  **Size:** L

#### Why

The synthetic lab is a fast, honest regression gate, but the agents must be built
against the signals a production guard really sees — real OpenSSH, a real
database, real kernel and service logs — and measured against the industry
standard for adversary emulation. An enterprise buyer trusts a number earned on a
real environment against real MITRE ATT&CK operations, not a toy. This story adds
that real terrain and runs MITRE Caldera on it, while keeping the millisecond
synthetic gate for every pull request.

#### Decision

- A **real Linux terrain** beside the synthetic lab ([ADR-009](../adr/009-real-linux-terrain.md)):
  real base images, a real SSH service, a real database, real logs. Hosts, zones
  and roles come from the same `topology.json`; a terrain profile selects which
  implementation (toy or real) runs. The real terrain is the release benchmark,
  never the CI smoke.
- **MITRE Caldera** drives the adversary ([ADR-010](../adr/010-caldera-adversary-emulation.md)):
  a pinned Caldera server on an isolated network and `sandcat` agents on the
  real-terrain hosts, a new `release_only` attacker level with pinned adversary
  profiles, reduced to the bench's existing ground-truth and telemetry shape.
- The metrics, scoreboard and regression gate are unchanged; a real-terrain run is
  compared only against a real-terrain baseline (the shared-scenario rule already
  forbids mixing terrains).

#### Behaviour

| Where | Before | After |
|---|---|---|
| lab | one synthetic terrain | + a real-Linux terrain, selected by profile |
| services | stdlib Python imitations | real OpenSSH, a real database, real logs on the real terrain |
| attacker levels | recruit, veteran, AI adversary | + a Caldera level (release-only) |
| telemetry | emitted `events` | a reader that turns real logs into the same `events` shape |
| bench | one baseline family | + a real-terrain baseline family, out of CI |

#### Acceptance criteria

- [ ] The real terrain starts from `topology.json` on the isolated, internet-free
      networks of ADR-003, under Docker and Podman, with no engine-specific option.
- [ ] A real SSH login, a real database read and a real scan happen on the real
      terrain and are turned into the bench's `events` shape by a telemetry reader.
- [ ] The synthetic lab and its CI smoke are unchanged and still run in seconds.
- [ ] A Caldera server and at least one `sandcat` agent run against the real
      terrain from a pinned version and a pinned adversary profile; the operation
      is reduced to ground-truth steps carrying their ATT&CK technique ids.
- [ ] The Caldera level is `release_only`: the CI smoke never starts it, and no
      test makes a network call or needs the Caldera image.
- [ ] A real-terrain baseline is recorded and compared only against a real-terrain
      baseline; the regression gate behaves as before.
- [ ] The Caldera image and agent are pinned by version and digest, fetched by a
      setup step, never vendored, and confined to lab networks.
- [ ] Tests cover the telemetry reader and the Caldera-to-ground-truth reduction
      with fixtures, not a live server.

#### Out of scope

- The guard that consumes this terrain's telemetry (ARM-7, Rust).
- Windows or cloud-VM terrain (a later profile).
- Assumed-breach hunting and eviction on an already-compromised terrain (ARM-9).
