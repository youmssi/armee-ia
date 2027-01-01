# shù handbook

An army of cooperating defence agents, commanded by the *Art of War*: guards on each machine,
patrols on the network, decoys, sector colonels and a strategist, the *général*, above them.
Every claim is measured in an isolated lab, and a version whose doctrine score drops is never
shipped.

This handbook is for the team that installs, runs and changes the army. The product overview,
the doctrine and the current baseline are in the
[README](https://github.com/youmssi/armee-ia#readme). shù is a product of
[MRVIN100](https://mrvin100.de); its site is [shù.mrvin100.de](https://xn--sh-pka.mrvin100.de).

## What is in the repository

| Unit | Language | What it is |
|---|---|---|
| `lab/` | Python (stdlib), containers | the isolated terrain: three zones, five machines, simulated users and the attacker |
| `bench/` | Python 3.11+ | replays the scenarios in the lab, turns the logs into measures and scores the doctrine; the `python -m bench` CLI |
| `doctrine/` | YAML (French) | the 19 principles of the *Art of War* as measurable criteria |
| `agents/` | Rust | the `guard` and the `patrol` |
| `hq/` | Go | the headquarters: live runs over SSE and the général's command board |
| `console/` | TypeScript (Next.js) | the web console: the terrain map, replays, live runs |
| `proto/`, `gen/` | Protobuf | the signed contracts between the agents and hq |

The reasons behind each choice are in the [decisions](adr/README.md); the target shape of the
system is in
[ARCHITECTURE.md](https://github.com/youmssi/armee-ia/blob/develop/ARCHITECTURE.md).

## Where to start

1. [Install](installation.md) the tools and check the installation with a short lab run.
2. Learn the [settings and the checks](environments-and-tests.md), the
   [CLI](cli.md) and the [hq API](api.md).
3. Read the hard rules in
   [AGENTS.md](https://github.com/youmssi/armee-ia/blob/develop/AGENTS.md) and the workflow in
   [CONTRIBUTING.md](https://github.com/youmssi/armee-ia/blob/develop/CONTRIBUTING.md): one
   story, one branch, Conventional Commits with a `Refs: ARM-<n>` trailer, no merge without
   green checks.
4. Read the [engineering principles](engineering/principles.md).
5. Pick the next story in the [backlog](backlog/README.md).
6. For the project's history and direction, read the [handoff overview](HANDOFF.md) and the
   [vision notes](vision/README.md) (both in French).

## This site

The pages are the Markdown files under `docs/`. To read them with navigation and search on
your machine:

```bash
pip install -e ".[docs]"
mkdocs serve                  # http://127.0.0.1:8000
```

`mkdocs build --strict` is what CI runs; it writes the site to `site/`. Why this tool and how
it relates to the future customer site: [ADR-035](adr/035-team-handbook-site.md).
