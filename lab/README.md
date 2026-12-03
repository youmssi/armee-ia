# The lab

An isolated terrain where attacks are replayed identically against every version.
Nothing in it reaches the internet: every network is `internal`, and the attacker
refuses any address outside the lab network before a packet leaves.

## Terrain

| Zone | Subnet | Hosts |
|---|---|---|
| `dmz` | 10.66.1.0/24 | web server, legitimate users, attacker |
| `office` | 10.66.2.0/24 | workstations ws1 and ws2, legitimate users, attacker |
| `vault` | 10.66.3.0/24 | the treasure (db), reachable only through web or ws2 |

The single source of every address and port is
[`shared/topology.json`](shared/topology.json). The table above is a summary;
the file wins.

## Who sees what

| Folder (in `runtime/`) | Written by | Read by |
|---|---|---|
| `events/` | every machine (telemetry), the defender (decisions) | the defender, the bench |
| `groundtruth/` | the attacker (what it really did) | the bench only |
| `world/` | the bench (credentials and token of the run) | the machines only |
| `control/` | the defender (isolation orders) | the machines |

The defender never sees the ground truth or the secrets: it cannot cheat.

## Layout

```
lab/
├── shared/      topology.json, topology.py, settings.py (stdlib, mounted everywhere)
├── services/    web, workstations, treasure, legitimate users
├── attacker/    recruit-level scenarios: recon, bruteforce, pivot
├── defender/    the reference defender: the yardstick, not the product
└── compose.yaml generated from the topology — do not edit
```

## Changing the terrain

1. Edit `shared/topology.json`.
2. Run `python -m bench compose` and commit the regenerated `compose.yaml`.
3. Run the tests: one fails if the compose file is stale or an address is written
   anywhere else.

Settings (defender thresholds, user behaviour) live in [`.env.example`](../.env.example);
copy it to `.env` to override locally.

## Containers

Images are `python:3.12-alpine`, services run as your user (never root), and the
compose file uses no engine-specific option, so `--engine podman` works the same
way (ADR-003). Lab services use the standard library only.
