# The real terrain

The same lab, run on real services instead of imitations (ADR-009). Where the
[synthetic lab](../README.md) runs stdlib programs that *speak like* a login server
or a database, this runs the real thing: a real **OpenSSH** server, a real
**PostgreSQL**, a real **nginx**. Their logs are the signal a production guard reads.

The synthetic lab stays the millisecond regression gate that CI runs on every push.
The real terrain is the **release benchmark**: slower, real, and the closest proof
that a guard reads a production host. It runs out of CI, by hand or before a release.

## Why both

A rule that scores well against an imitation has only been shown to beat that
imitation. The real terrain answers a stricter question — does the defender read the
logs a real OpenSSH and a real PostgreSQL actually write? — without giving up the
fast synthetic gate that keeps every commit honest.

Both terrains come from the one source, [`shared/topology.json`](../shared/topology.json):
same zones, same addresses, same hosts. Only the services differ.

## How a real log becomes a score

```
real sshd / postgres / nginx logs
        │  docker compose logs -f
        ▼
  bench.realterrain  (parse_sshd, parse_postgres, parse_nginx)
        │  auth_ok · auth_fail · db_auth_fail · treasure_access · http_request
        ▼
  runtime-real/events/<host>.jsonl   ← the same events the synthetic lab emits
        │
        ▼
  the reference defender, the metrics, the scoreboard   (unchanged)
```

A host-side reader tails each service's container logs and turns them into the very
events the synthetic services write for themselves. Everything downstream — the
defender, [`metrics.py`](../../bench/metrics.py), the doctrine — is identical to CI.

## The intrusion is real

The attacker ([`attacker/`](attacker)) does not speak a protocol to an imitation. It
brute-forces the real `sshd` with `sshpass`, logs in for real, reads the looted token
from a real home directory, and pivots to the real PostgreSQL with a real `psql` run
**from the foothold** — so the treasure logs the connection as coming from the
workstation, exactly as in a real intrusion. Every step is still recorded as ground
truth with its MITRE ATT&CK technique, so the bench reads it unchanged.

Nothing here invents an exploit: it is ordinary `ssh` and `psql` against the lab's own
machines. Every network is `internal` — nothing reaches the internet — and the
attacker refuses any address outside the lab network before a packet leaves.

## What it measures today, and what it does not

The real baseline measures the **guard's host telemetry**: a brute force seen on a real
sshd, and a bad-then-good database login seen on a real PostgreSQL. The defender detects
and times the intrusion from those real logs. **Deception** is tested too (ARM-12): the
decoy host `backup` is a tripwire, and a tarpit on it detains a scanner (ARM-13). And a
**legitimate-user emulator** (ARM-14, [ADR-017](../../docs/adr/017-legitimate-users-on-the-real-terrain.md))
now logs in to the real workstations alongside the intrusion, so `false_alert_rate` is
measured against real benign traffic rather than being a vacuous zero.

It does **not** yet:

- run a **benign database client** against the real treasure, so the hunt's grace window
  is still exercised only by the attacker, not by legitimate database traffic.
- crowd the terrain with **many employees** — one real user logs in today, not a busy,
  bursty office; heavier and more varied benign load comes later.

## The guard enforces the order (release only)

The reference defender *decides* — it writes an isolation order to `/control` — but
the real OpenSSH and PostgreSQL do not read that file, so on the real terrain the order
has no teeth. The **guard** (ARM-7, [ADR-011](../../docs/adr/011-guard-enforcement-model.md))
is the hand that carries it out. It is a small Rust agent ([`agents/guard`](../../agents/guard))
that runs as a sidecar sharing the treasure's network namespace and, with `NET_ADMIN`,
reconciles that namespace's `nftables` ruleset to the order — dropping inbound from
every isolated source.

```
defender  →  /control/isolated.json  →  guard  →  nftables in the treasure's netns
 (decides)        (the order)          (the hand)   (a dropped source never reaches
                                                     the real PostgreSQL)
```

So on the bad-then-good database pivot, the bad token is detected, the guard drops the
compromised source, and the follow-up connection is refused before PostgreSQL sees it:
the attacker's objective fails and `treasure_intact` reads 1. Brain and hand stay
separate — the defender decides and the bench times it; the guard enforces and the
bench measures the outcome. Enforcement is release-only (it needs `NET_ADMIN` and a
shared namespace) and never runs in CI.

```bash
# The same intrusion, decided without enforcement vs. decided and enforced:
python -m bench run --terrain real --adversary caldera --defense reference --reps 1 --label v1-ref
python -m bench run --terrain real --adversary caldera --defense guard --reps 1 --label v1-guard
```

## The vanguard evicts the foothold (release only)

The treasure shield keeps the intruder out of the jewel; it does nothing about the
ground the intruder already holds. The **vanguard** (ARM-9,
[ADR-012](../../docs/adr/012-foothold-eviction.md)) closes that: a guard sidecar on
**every** machine, and a quarantine that cuts a named host off in *both* directions
(not just inbound). When the defender attributes the intrusion to the foothold — it
writes that host into the order — the foothold's own guard severs it, so the attacker
resident there can reach nothing: not the treasure, not the web host, nowhere.

```
defender  →  /control  →  guard on the foothold  →  nftables (in AND out)
 (names ws2)   (order)       (the hand)             (ws2 reaches nothing: evicted)
```

`--defense guard` starts the treasure guard alone (the ARM-7 shield, unchanged);
`--defense vanguard` starts the whole mesh. A new measure, `foothold_contained`, probes
from the foothold at the end of a run whether downstream targets still answer, and lights
the firebreak principle `coupe_feu`:

| `--defense` | treasure reachable from ws2 | web reachable from ws2 | `foothold_contained` |
|---|---|---|---|
| `none` / `reference` | yes | yes | 0.0 |
| `guard` (treasure shield) | no | yes | 0.5 |
| `vanguard` (foothold evicted) | no | no | 1.0 |

```bash
# Decided and shielded at the treasure vs. decided and the foothold evicted:
python -m bench run --terrain real --adversary caldera --defense guard --reps 1 --label v1-guard
python -m bench run --terrain real --adversary caldera --defense vanguard --reps 1 --label v1-vanguard
```

## A real adversary: MITRE Caldera (release only)

Beyond our own hand-written attacker, the real terrain can be driven by a real
adversary-emulation framework — **MITRE Caldera** (ADR-010). A pinned Caldera server
is added by an overlay, a `sandcat` agent is planted on a workstation (the compromised
foothold), and a pinned adversary runs a full ATT&CK kill chain against the **real**
PostgreSQL: scan (T1046) → loot the token (T1552.001) → pivot with a wrong credential
(T1021) → read the treasure with the looted token (T1041).

```
MITRE Caldera operation  (sandcat agent on a workstation)
        │  operation report  (driven over REST from inside the container)
        ▼
  bench.caldera.reduce_report
        │  the same attack_step ground truth the hand-written attacker emits
        ▼
  runtime-real/groundtruth/attacker.jsonl   ← defender, metrics, scoreboard unchanged
```

The server is pinned by **version and digest** and treated as untrusted input: it has
**no published port and no outbound access**, so the bench drives its REST API from
*inside* the container, and the pinned adversary and abilities are mounted read-only
into its stockpile — the run is reproducible from version control, not from whatever
the image ships. This level is **release only**: it is never started in CI (it is slow
and pulls a container image), and it runs standalone under the `ai_adversary` level, so
it never perturbs the other tracks.

```bash
python -m bench run --terrain real --adversary caldera --reps 1 \
    --label v1-real-caldera --defense reference
```

## Run it

```bash
python -m bench compose --real                       # regenerate lab/real/compose.yaml
python -m bench run --terrain real --defense none --reps 3 --label v1-real-none
python -m bench run --terrain real --defense reference --reps 3 \
    --label v1-real-reference --baseline results/v1-real-none.json
```

Each run force-recreates the services so PostgreSQL re-reads the run's token and the
sshd homes are clean. Settings come from [`.env`](../../.env.example) as in the
synthetic lab. `--engine podman` works the same way (ADR-003).

## Layout

```
lab/real/
├── workstation/   Dockerfile + entrypoint: a real OpenSSH host, seeded from the world
├── attacker/      real toolkit: brute force the real sshd, pivot with real psql
├── caldera/       release-only MITRE Caldera: driver + pinned adversary and abilities
├── caldera.yaml   release-only overlay: the digest-pinned Caldera server (no egress)
├── compose.yaml   generated from the topology by `bench compose --real` — do not edit
└── runtime-real/  per-run world, events, control, ground truth (git-ignored)
```

The treasure is the stock `postgres` image with connection logging on and the client
host in every line's prefix; the web host is the stock `nginx` image. Both are treated
as terrain, never given outbound access. The workstation is the one built image: a
pinned Debian with a real `sshd`, seeded with the run's users and looted file.
