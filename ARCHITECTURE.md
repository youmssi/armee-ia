# Architecture

The target shape of the system and where each part lives. The reasons are in
[`docs/adr/`](docs/adr/). Any new structural decision goes through an ADR before
the code.

## Overview

Three tiers, following the hierarchy of the design dossier. The lower the tier,
the faster, smaller and more distributed; the higher, the slower, more central and
more deliberate.

```
 ┌──────────────── Headquarters (customer premises or our cloud) ──────────────────────────┐
 │                                                                                          │
 │   hq  (Go, modular monolith, one binary)                     general  (Python)           │
 │   ┌──────────┬──────────┬───────────┬──────────┐             ┌────────────────────────┐  │
 │   │ identity │ fleet    │ telemetry │ doctrine │   gRPC      │ network map, risk,     │  │
 │   ├──────────┼──────────┼───────────┼──────────┤ ◄─────────► │ game theory, RL, LLM   │  │
 │   │ orders   │ incidents│ intel     │ tenancy  │             │ (vLLM / Ollama)        │  │
 │   ├──────────┴──────────┴───────────┴──────────┤             └────────────────────────┘  │
 │   │ api (REST + OpenAPI for clients)            │              separate unit, optional,   │
 │   └─────────────────────────────────────────────┘              GPU when needed            │
 │                 PostgreSQL · NATS JetStream                                               │
 └───────────────────────────────────────▲──────────────────────────────────────────────────┘
                                         │ NATS (mTLS + signed Protobuf messages)
 ┌──────────── Sector ───────────────────┴─────────────────┐
 │ colonel = the same hq binary, started in "colonel" role │   one per zone
 └────────────▲──────────────────────────▲─────────────────┘
              │                          │
 ┌─ Machine ──┴────────────┐  ┌─ Network ─┴────────────────┐  ┌─ Decoys ──────────────────┐
 │ guard (Rust, native     │  │ patrol (Rust): network     │  │ fake accounts, files and  │
 │ service; eBPF/ETW/ES)   │  │ sensor, k3s appliance,     │  │ services — the "peasant   │
 │ reflex: isolate         │  │ agentless devices          │  │ soldiers"                 │
 └─────────────────────────┘  └────────────────────────────┘  └───────────────────────────┘

 Clients (separate repository armee-ia-clients): web console, mobile app.
 They only see the hq REST API, through its published OpenAPI contract.
```

## Repository versus runtime

A monorepo is how the **source** is organised, not what runs. Every unit below is
built, versioned and deployed on its own. A machine that runs a guard receives
the guard binary and nothing else; a small customer can run `hq` without
`general`. Production weight is decided by the deployable units, not by the
repository (ADR-001).

## Deployable units

| Unit | Language | Where it runs | Why it is its own unit |
|---|---|---|---|
| `guard` | Rust | each machine, **native system service** (not a container) | must see the kernel; tiny, memory-safe |
| `patrol` | Rust | network appliance (k3s) or VM | sees traffic, not processes |
| `decoys` | Rust or Go | on machines and as standalone services | own lifecycle; must look like real services |
| `hq` | Go | OCI image; roles `hq` and `colonel` | the business core: **a modular monolith** (ADR-002) |
| `general` | Python | OCI image, with or without GPU | different runtime and load profile (models, GPU) |
| console, mobile | TypeScript | repository `armee-ia-clients` | different toolchain, team and release pace (ADR-001) |

Rule: a new deployable unit needs a **different runtime** or a **different load
profile**. A business boundary alone stays a module of `hq`.

### The général is not a module of `hq`

`general` is a separate process that `hq` calls over gRPC. It can run on a GPU
node, be scaled or restarted on its own, or be absent. When it is unreachable,
`hq` and the colonels keep defending with the rule-based doctrine: the général is
never a single point of failure (design dossier, section 5).

## Modules of `hq`

| Module | Responsibility |
|---|---|
| `identity` | device enrolment (token, browser sign-in, QR code), keys, revocation |
| `fleet` | machine inventory, asset value, network zones (the nine terrains) |
| `telemetry` | ingestion of standard reports, retention |
| `doctrine` | rules, thresholds, doctrine versions, distribution to agents |
| `orders` | signed orders (isolate, divert, revoke), human approval of grave actions |
| `incidents` | grouping alerts, timeline, reports |
| `intel` | anonymised intelligence shared between customers |
| `tenancy` | customers, subscriptions, plans |
| `api` | REST API for the console, the mobile app and the installer CLI |

Module rules (see `docs/engineering/backend.md`):

- each module exposes an `api` package and keeps the rest `internal`; boundaries
  are checked in CI;
- each module owns its PostgreSQL schema; no join across schemas;
- modules interact through their `api` or through internal events, so a module
  can be extracted into a service later without a rewrite.

## Contracts

- **Agents ↔ `hq`:** Protobuf messages in `proto/`, generated for Rust, Go and
  Python, carried over NATS with mTLS and signed with Ed25519 (ADR-004). The
  standard report ("what, where, severity, action already taken") and its signed
  envelope are the first contract (`proto/armee/v1/`); the signing library is in
  `security/` (Python today). NATS transport arrives with a producer and a
  consumer.
- **Clients ↔ `hq`:** REST under a versioned base path, OpenAPI generated from
  `hq` and published; `armee-ia-clients` generates its types from it.

## The bench is part of the architecture

`lab/`, `bench/` and `doctrine/` are not side projects: CI uses them to refuse any
version whose doctrine score drops. Every new unit must run in the lab before it
ships. The lab also carries the first **decoys** as terrain — a bait host, bait
accounts, bait files and honeytokens — which make the principle *« toute guerre
repose sur la tromperie »* measurable; the standalone `decoys` unit (Rust) that
runs in production is a later phase.

## Target repository layout

```
armee-ia/
├── AGENTS.md · CLAUDE.md · CONTRIBUTING.md · ARCHITECTURE.md · README.md
├── docs/{engineering,adr,backlog,templates}/
├── doctrine/            the 19 principles and their thresholds   (Phase 0)
├── lab/                 the isolated terrain                     (Phase 0)
├── bench/               scenarios, metrics, scoreboard           (Phase 0)
├── proto/               shared Protobuf contracts                (Phase 1)
├── agents/{guard,decoys,patrol}/   Rust                          (Phase 1, 3)
├── hq/                  Go modular monolith                      (Phase 2)
├── general/             Python                                   (Phase 4)
└── deploy/              compose, Helm/k3s, install scripts       (Phase 2+)
```

Folders are created when their first story lands, not before.
