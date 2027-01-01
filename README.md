<div align="center">

<img src="docs/assets/logo.svg" width="112" alt="shù emblem: a shield holding a hierarchy of one strategist, two colonels and four guards">

# shù

*shù* is the Ghomala' word for war. The command is `shu`.
A product of [MRVIN100](https://mrvin100.de) · [shù.mrvin100.de](https://xn--sh-pka.mrvin100.de)

**An army of cooperating defence agents, commanded by the *Art of War*.**

Guards on every machine, patrols on the network, decoys in the shadows, colonels
for each sector and a strategist above them — protecting a company, a hospital,
an airport or a family.

[![CI](https://github.com/youmssi/armee-ia/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/youmssi/armee-ia/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-0f172a.svg)](LICENSE)
[![Phase](https://img.shields.io/badge/phase-1%20%C2%B7%20first%20agents-b08d57.svg)](docs/backlog/README.md)
![Rust](https://img.shields.io/badge/agents-Rust-0f172a.svg)
![Go](https://img.shields.io/badge/hq-Go-0f172a.svg)
![Python](https://img.shields.io/badge/general-Python%203.12-0f172a.svg)

[Why](#why) · [How it works](#how-it-works) · [The doctrine](#the-doctrine) ·
[The bench](#the-bench) · [Quick start](#quick-start) · [Roadmap](#roadmap) · [Contributing](#contributing) ·
[Security](#security)

</div>

---

> *« Celui qui connaît l'ennemi et se connaît lui-même livrera cent batailles
> sans péril. »*
> — Sun Tzu, *L'Art de la guerre*, translated by Joseph-Marie Amiot, 1772

## Why

Most defence tools are a single wall: one product, one console, one analyst who
reads the alerts in the morning. Attacks no longer wait for the morning. An
intruder who lands on a workstation reaches the database in minutes, and
increasingly an autonomous attack agent does it in seconds.

shù organises defence the way an army is organised:

- **Reflexes at the edge.** The guard on a machine isolates it on its own, in
  under a second, without asking anyone.
- **Judgement in the middle.** Colonels correlate what their sector sees and
  decide what the guards cannot.
- **Strategy at the top.** The général studies the whole terrain, anticipates
  the next move and sets decoys where the attacker will look.
- **No single point of failure.** If the général falls silent, the colonels and
  guards keep defending with the doctrine.

And every claim is measured: a version whose doctrine score drops is never shipped.

## How it works

```mermaid
flowchart TB
    subgraph HQ["Headquarters"]
        hq["<b>hq</b> · Go modular monolith<br/>identity · fleet · telemetry · doctrine<br/>orders · incidents · intel · tenancy · api"]
        gen["<b>général</b> · Python<br/>network map · risk · game theory · models"]
        hq <-->|gRPC| gen
    end
    subgraph Sector["Each sector"]
        col["<b>colonel</b><br/>same hq binary, colonel role"]
    end
    guard["<b>guard</b> · Rust<br/>native service on each machine"]
    patrol["<b>patrol</b> · Rust<br/>network sensor"]
    decoys["<b>decoys</b><br/>fake accounts, files, services"]
    clients["Web console · mobile app<br/><i>armee-ia-clients</i>"]

    col <-->|NATS · mTLS · signed Protobuf| hq
    guard --> col
    patrol --> col
    decoys --> col
    clients -->|REST · OpenAPI| hq
```

| Rank | Unit | Role | Reacts in |
|---|---|---|---|
| Soldier | `guard` | watches one machine; isolates it on its own | < 1 s |
| Patrol | `patrol` | watches the network and devices that cannot host a guard | seconds |
| Peasant soldiers | `decoys` | fake accounts, files and services that only an intruder touches | on contact |
| Colonel | `hq` (colonel role) | correlates a sector, gives orders, asks for human approval | seconds |
| Général | `general` | strategy across the whole terrain; optional | minutes |

Every message between ranks is a Protobuf contract, signed with Ed25519 and
carried over NATS with mutual TLS: a stolen colonel cannot forge a général's
order. Details in [`ARCHITECTURE.md`](ARCHITECTURE.md) and the
[architecture decisions](docs/adr/README.md).

## The doctrine

Nineteen principles from the *Art of War*, each turned into measurable criteria
and scored from 0 to 10. A principle enters the scoreboard in the phase that
builds what it needs.

| Phase | Principles |
|---|---|
| **0** · lab & bench | Le Ciel (time) · Le Commandement · Connaître l'ennemi et soi-même |
| **1** · first agents | Toute guerre repose sur la tromperie · Épuiser l'ennemi |
| **2** · headquarters | La Voie (cohesion) · La Méthode · Concentration et économie des forces |
| **3** · patrols | Le feu et le coupe-feu |
| **4** · the général | La Terre · Vaincre sans combattre · Attaquer la stratégie · Être comme l'eau · Être sans forme · Les neuf terrains |
| **5** · counter-moves | Éviter le fort, frapper le faible · Ne pas acculer l'ennemi |
| **6** · intelligence | L'emploi des espions · Les cinq espions |

The doctrine is written in French, in Amiot's words, because the wording carries
the meaning ([ADR-006](docs/adr/006-documentation-language.md)).

## The bench

An isolated lab — three network zones, five machines, simulated users and an
attacker that refuses any target outside the lab — replays the same attacks
against every version. Three attacker levels: **recruit** (scripts),
**veteran** (evasive techniques mapped to MITRE ATT&CK) and **AI adversary** (an
LLM that reasons and adapts, calling only the lab's own actions — never a shell or
the internet).

Current baseline, recruit and veteran levels, 30 runs per scenario
([full report](reports/v2-reference.md)):

| | No defence | Reference defender |
|---|:---:|:---:|
| Recruit pivot (R3) reaches the treasure | 30 / 30 | **0 / 30** |
| Veteran quiet recon (V1) detected | 0 / 30 | **30 / 30** |
| Veteran with stolen credentials (V2) reaches the treasure | 30 / 30 | 30 / 30 |
| *« Toute guerre repose sur la tromperie »* (deception) | — | **9.9 / 10** |
| Connaître l'ennemi · Le Ciel · Le Commandement | 0 | **7.0 · 4.0 · 4.0** |
| Median time to isolation (recruit) | — | **≈ 0.2 s** |

Decoys close the gap the thresholds could not: the quiet veteran that no counter
can catch now trips a bait host on its first knock. The stolen-credentials
veteran (V2), which walks straight to a real file, still reaches the treasure —
the gap the guard and the général must close next.

## Quick start

Requirements: Python 3.11+, and Docker or Podman with compose.

```bash
git clone https://github.com/youmssi/armee-ia.git && cd armee-ia
pip install -e ".[dev]"
python -m pytest -q                                   # unit tests, no containers

# Replay the attacks: without defence, then with the reference defender
python -m bench run --defense none      --reps 3 --seed 1 --label try-none
python -m bench run --defense reference --reps 3 --seed 1 --label try-reference \
    --baseline results/try-none.json
```

The report lands in `reports/try-reference.md`. Add `--engine podman` to use
Podman. How the lab and the bench work: [`lab/`](lab/README.md),
[`bench/`](bench/README.md).

See the terrain as a map — zones, machines, and the army's agents on them,
rendered from the topology into one self-contained HTML file (the first piece of
the console, [ADR-019](docs/adr/019-console-terrain-map.md)):

```bash
python -m bench view --out reports/terrain.html   # open it in a browser
```

See the army's **combat methods** — the catalogue of techniques (MITRE ATT&CK),
each with its layer, tools and training ground, and a check that it stays sound
([ADR-023](docs/adr/023-competency-model.md)):

```bash
python -m bench catalogue
```

Watch the **exploration engine** discover a tactic: it searches a password space on
a synthetic terrain, finds the credential that works, and promotes it only if it holds
across seeds ([ADR-024](docs/adr/024-exploration-engine.md)):

```bash
python -m bench explore                            # proposer (a): parameter search
python -m bench plan                               # proposer (b): discover the attack chain
python -m bench promote --method T1110             # validate on the real terrain, graduate it
python -m bench train --unit recrue                # a unit trains on the playbook and masters it
python -m bench assault --objective T1213           # the hierarchy covers it; elite for the hard parts
python -m bench campaign --objective T1213           # close the loop: a unit discovers & trains its gaps
python -m bench console-data                          # write the competency snapshot the console renders
python -m bench defense-catalogue                     # the defender's methods, graded by real measures
python -m bench capabilities                          # every capability, attack and defence; checks each trains
python -m bench defender-grades                       # each defense tier's proficiency, honestly graded
python -m bench elite --fake                          # proposer (c): the elite LLM proposes, the gate decides
shu --plan contain-foothold:ws2,isolate-zone:office   # the terminal général (needs hq); same as python -m bench general
```

Or run the console — the web app that shows the same map live, and will replay an
attack over it ([`console/`](console/README.md), [ADR-020](docs/adr/020-console-app.md)):

```bash
cd console && npm install && npm run dev        # http://localhost:3000
```

## Roadmap

| Phase | Goal | Status |
|---|---|---|
| 0 | Isolated lab, test bench, first measured principles | done |
| 1 | Report contract, decoys, guard prototype (Linux) | in progress |
| 2 | Headquarters (`hq`), enrolment, signed orders, API reference | planned |
| 3 | Patrols and agentless devices | planned |
| 4 | The général: network map, risk, deception strategy | planned |
| 5 | Measured counter-moves | planned |
| 6 | Web console, mobile app, documentation site, shared intelligence | planned |

Stories and acceptance criteria: [`docs/backlog/`](docs/backlog/README.md).

## Repository

```
armee-ia/
├── ARCHITECTURE.md      units, modules, contracts
├── CONTRIBUTING.md      branches, stories, commits, review, release
├── AGENTS.md            hard rules and checks for every contributor
├── SECURITY.md          how to report a vulnerability
├── docs/
│   ├── adr/             architecture decisions
│   ├── backlog/         stories (ARM-<n>)
│   ├── engineering/     principles and backend guides
│   └── templates/       story and ADR templates
├── doctrine/            the 19 principles (French)
├── lab/                 the isolated terrain
├── bench/               scenarios, measures, scoreboard
├── results/ reports/    committed baselines
├── proto/  agents/                Phase 1
├── hq/                            Phase 2
└── general/                       Phase 4
```

Folders arrive with the story that needs them. The team handbook (install, run,
configure, test) is built from `docs/` with MkDocs Material: `pip install -e ".[docs]"`
then `mkdocs serve` ([ADR-035](docs/adr/035-team-handbook-site.md)). The customer
documentation site (Fumadocs, with a Scalar API reference) will live with the clients
([ADR-007](docs/adr/007-documentation-site.md)).

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) first. In short: one story, one branch
`arm-<n>-<slug>` from `develop`, Conventional Commits with a `Refs: ARM-<n>`
trailer, squash-merge, and no merge without green checks — including the bench
when an agent or the doctrine changes.

## Security

Please do not open a public issue for a vulnerability. See
[`SECURITY.md`](SECURITY.md).

Attack tooling in this repository runs only inside the isolated lab, against the
lab's own machines. No real malware, ever.

## Licence

[MIT](LICENSE) © 2026 MRVIN100 Org.
