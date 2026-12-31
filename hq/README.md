# hq

The headquarters (Go). The first live surface of the army: it holds the runs
being executed and streams their events to clients as they happen
([ADR-025](../docs/adr/025-hq-live-stream.md)). This is an early cut — runs are
kept in memory; persistence and the bus come later, behind the same routes.

## Run

```bash
go run ./hq/cmd/hq            # listens on :8081 (override with HQ_ADDR)
HQ_DATA_DIR=./hq-data go run ./hq/cmd/hq   # persist runs; history survives a restart
go test ./hq/...             # unit + httptest
```

Without `HQ_DATA_DIR` hq keeps runs in memory. With it, each run is an append-only
JSONL file under the directory, reloaded on startup (ADR-025) — a database and the bus
sit behind the same `Store` interface later. `HQ_MAX_RUNS=N` keeps at most N runs,
evicting the oldest (from memory and disk) as new ones arrive; unset means unlimited.

## API (under `/v1`)

| Route | Does |
| --- | --- |
| `GET /v1/healthz` | liveness |
| `GET /v1/runs` | the runs hq knows, newest last (scenario, defense, status, event count) |
| `GET /v1/summary` | the général's battlefield roll-up: run counts (total, running, done), total events, `byScenario`, `byDefense`, `outcomes` (finished-run tallies `{held, total}` per binary measure) and `byArchetype` (finished runs by the intruder they faced: `soldat`, `eclaireur`) |
| `POST /v1/runs/{id}/events?scenario=&defense=` | ingest one event (flat JSON, as in an episode); creates the run on first sight |
| `POST /v1/runs/{id}/finish` | mark the run done; optional body `{"measures": {...}, "archetype": "soldat"}` records the run's outcome and the intruder it faced (an unknown archetype is dropped) |
| `GET /v1/runs/{id}/summary` | the général's roll-up: run info, the events broken down `byType` and `byHost`, and the `measures` (outcome: `treasure_intact`, `detected`, …) once finished |
| `GET /v1/runs/{id}/stream` | **SSE**: the events so far, then each new one live, until the run finishes |
| `GET /v1/command` | the général's board (ADR-029): the threshold, every proposal with its route and state, and the `autopilot` / `awaiting` tallies |
| `POST /v1/command` | seed (replace) the board with the proposals the bench drafted |
| `POST /v1/command/proposals` | append one proposal, as the terminal général does order by order (ARM-84); answers it with a fresh id. A proposal never arrives decided: escalated starts `pending`, autopilot is `done` |
| `POST /v1/command/{id}/approve` · `/reject` | a human général decides an escalated proposal; body `{"approver": "...", "note": "..."}`; a machine approver (`ai`, `engine`, `autopilot`, empty) is refused |

## See it stream

```bash
HQ_ADDR=:8081 go run ./hq/cmd/hq &
# create the run, then tail its live stream
curl -s -X POST ':8081/v1/runs/demo/events?scenario=R3-pivot&defense=vanguard' \
  -d '{"type":"auth_ok","host":"ws1"}'
curl -sN :8081/v1/runs/demo/stream &        # replays auth_ok, then follows
curl -s -X POST ':8081/v1/runs/demo/events' -d '{"type":"port_probe","host":"ws1"}'
```

The stream prints the replayed event first, then `port_probe` the moment it is
posted.

To feed it a whole captured run instead of hand-posting events, use the bench
emitter, which paces an episode onto this surface by its own timestamps:

```bash
python -m bench emit episodes/none-R3-pivot.json --hq http://localhost:8081 --speed 8
```
