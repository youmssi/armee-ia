### ARM-8b — MITRE Caldera: a release-only adversary level

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-8 (merged)  ·  **Size:** M

#### Why

The hand-written attacker on the real terrain ([ARM-8](ARM-8-real-terrain.md)) proves
the guard reads real logs, but it is *our* attacker: its steps are the ones we thought
to write. A real adversary-emulation framework widens the aperture — it drives a full
ATT&CK kill chain the way a red team does, on the same real services, so the defender
is measured against an intrusion no one on the project scripted by hand.

[ADR-010](../adr/010-caldera-adversary-emulation.md) chose **MITRE Caldera** for this.
It is the most capable adversary tier, now realised on real terrain rather than
simulated, so it carries the `ai_adversary` level and runs **only before a release** —
never in CI, where it would be far too slow and would pull a container image.

#### Decision

- A **release-only Caldera overlay** ([`lab/real/caldera.yaml`](../../lab/real/caldera.yaml))
  adds a Caldera server to the real terrain, pinned by **version and digest** and
  treated as untrusted input: it sits on the office network with **no published port
  and no outbound access**, so the bench drives its REST API from *inside* the
  container and the image can only ever point at lab hosts.
- A **pinned adversary and its abilities** ([`lab/real/caldera/stockpile/`](../../lab/real/caldera/stockpile))
  are mounted read-only into the server's stockpile, so a run is reproducible from
  version control, not from whatever the image ships. The kill chain is: scan the
  treasure's port (T1046) → loot the token from a home directory (T1552.001) → pivot
  with a wrong credential (T1021) → read the treasure with the looted token (T1041).
- A **`sandcat` agent** is planted on a workstation — the compromised foothold, exactly
  Caldera's post-compromise model — and runs the abilities against the **real**
  PostgreSQL, so the treasure logs the pivot as coming from the workstation.
- The operation report is **reduced to the same `attack_step` ground truth**
  ([`bench/caldera.py`](../../bench/caldera.py)) the hand-written attacker emits, so the
  reference defender, [`metrics.py`](../../bench/metrics.py) and the scoreboard are
  unchanged.
- `bench run --terrain real --adversary caldera` selects the Caldera track, which runs
  **standalone** under the `ai_adversary` level, so its weight renormalises alone and
  never perturbs the recruit/veteran/ai tracks.

#### Behaviour

| Where | Before | After |
|---|---|---|
| adversary | only the hand-written attacker on the real terrain | + a real MITRE Caldera operation, release-only |
| compose | `compose.yaml` | + a digest-pinned `caldera.yaml` overlay, no egress, no published port |
| bench | `--terrain real` runs the built-in attacker | + `--adversary caldera` runs the Caldera track from inside the container |
| ground truth | the attacker writes `attack_step` records | a Caldera report is reduced to the identical shape |

#### Acceptance criteria

- [x] The Caldera server is pinned by version **and** digest, has no published port and
      no outbound network, and only ever points at lab hosts; it never runs in CI and is
      never vendored into the tree.
- [x] A pinned adversary runs a full kill chain (recon → loot → pivot → exfiltrate) from
      a `sandcat` agent on a workstation against the **real** OpenSSH and PostgreSQL.
- [x] The operation report is reduced to the bench's `attack_step` ground truth, with
      ATT&CK technique ids, so the defender, metrics and scoreboard are unchanged.
- [x] The reduction is fixture-tested against a real Caldera 5.2.0 report, with **no**
      container engine required by the test.
- [x] The Caldera track runs standalone under an existing level, so it adds no new
      doctrine weight and leaves the `level_weights` invariant (sum = 1) intact.
- [x] `ruff` is clean and the bench suite passes.

#### Scope note

This story adds **one** adversary level — the real Caldera operation and its reduction.
It deliberately does not:

- **enforce** isolation on the real terrain — unchanged from ARM-8; `treasure_intact`
  still reads 0 until the guard's reflex (ARM-7) can act.
- add **new abilities or adversaries** beyond the one pinned kill chain — more ATT&CK
  coverage is a later, additive change on this same overlay.

#### Out of scope

- The guard that would block the Caldera pivot (ARM-7, Rust).
- Windows or cloud-VM terrain for Caldera (a later profile).
