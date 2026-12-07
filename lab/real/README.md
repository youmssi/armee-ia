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

The first real baseline measures the **guard's host telemetry**: a brute force seen on
a real sshd, and a bad-then-good database login seen on a real PostgreSQL. The
defender detects and times the intrusion from those real logs.

It does **not** yet:

- **enforce** isolation — the defender decides and the bench times the decision, but
  nothing on the real terrain blocks the source yet. Enforcement is the guard's reflex
  (ARM-7). So `treasure_intact` reads 0 here even when the intruder is detected early:
  the honest picture is detection without a hand to act on it, for now.
- test **deception** — the real terrain has no real decoys yet, so the tromperie
  principle shows `—` on this track rather than a misleading zero.
- emulate **legitimate users** — the first baseline is the intrusion itself, without
  benign host noise. False-alert measurement on real traffic comes with that.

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
├── compose.yaml   generated from the topology by `bench compose --real` — do not edit
└── runtime-real/  per-run world, events, control, ground truth (git-ignored)
```

The treasure is the stock `postgres` image with connection logging on and the client
host in every line's prefix; the web host is the stock `nginx` image. Both are treated
as terrain, never given outbound access. The workstation is the one built image: a
pinned Debian with a real `sshd`, seeded with the run's users and looted file.
