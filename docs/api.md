# hq API

hq serves a small REST API under `/v1`: the runs it holds, their live event stream, and the
général's command board. The console and the bench are its clients. It answers JSON, allows
any origin (the console is served from another one) and has no authentication yet: run it only
on a trusted machine.

!!! note "No OpenAPI contract yet"
    ADR-001 and ADR-007 plan an OpenAPI contract published by hq, rendered by Scalar, from
    which client code (and a Postman or Bruno collection) would be generated. hq does not
    publish that contract yet, so there is no generated collection; the routes below are
    read from `hq/server.go` and checked against a running hq. When the contract lands,
    generate the collection from it rather than writing one by hand.

Start hq (it listens on `:8081`; settings in [Environments and tests](environments-and-tests.md#hq)):

```bash
go run ./hq/cmd/hq
```

## Routes

| Route | Does |
|---|---|
| `GET /v1/healthz` | liveness: `{"status":"ok"}` |
| `GET /v1/runs` | the runs hq knows, newest last: id, scenario, defense, status, event count |
| `GET /v1/summary` | the fleet roll-up: run counts, total events, `byScenario`, `byDefense`, `outcomes` (finished runs' `{held, total}` per binary measure) and `byArchetype` |
| `POST /v1/runs/{id}/events?scenario=&defense=` | ingest one event (flat JSON, as in an episode); creates the run on first sight |
| `POST /v1/runs/{id}/finish` | mark the run done; optional body `{"measures": {...}, "archetype": "soldat"}` (an unknown archetype is dropped) |
| `GET /v1/runs/{id}/summary` | one run: its info, events `byType` and `byHost`, and its `measures` once finished |
| `GET /v1/runs/{id}/stream` | Server-Sent Events: the events so far, then each new one live, then an `end` event when the run finishes |
| `GET /v1/command` | the général's board: the threshold, every proposal with its route and state, the `autopilot` and `awaiting` tallies |
| `POST /v1/command` | seed (replace) the board with the proposals the bench drafted |
| `POST /v1/command/proposals` | append one proposal; hq answers it with a fresh id. An escalated proposal starts `pending`, an autopilot one `done` |
| `POST /v1/command/{id}/approve`, `/reject` | a human général decides an escalated proposal; body `{"approver": "...", "note": "..."}`. A machine approver (`ai`, `engine`, `autopilot`, or empty) is refused |

## Try it

Each call below was run against a local hq; the answers are shortened only where noted.

```bash
HQ=localhost:8081

curl -s $HQ/v1/healthz
# {"status":"ok"}

# A run appears with its first event
curl -s -X POST "$HQ/v1/runs/demo/events?scenario=R3-pivot&defense=reference" \
  -d '{"type":"auth_ok","host":"ws1"}'
# {"id":"demo","scenario":"R3-pivot","defense":"reference","status":"running","events":1}

# Follow it live in another terminal (replays the events so far, then follows)
curl -sN $HQ/v1/runs/demo/stream
# data: {"type":"auth_ok","host":"ws1"}

# Finish it with its outcome
curl -s -X POST $HQ/v1/runs/demo/finish \
  -d '{"measures":{"treasure_intact":1},"archetype":"soldat"}'
# the stream prints:  event: end

curl -s $HQ/v1/runs/demo/summary
# {..., "byType":{"auth_ok":1},"byHost":{"ws1":1},"measures":{"treasure_intact":1},"archetype":"soldat"}

# The général's board: propose an order that needs a human, then decide it
curl -s -X POST $HQ/v1/command/proposals -d '{"action":"isolate-zone:office",
  "level":"MANEUVER","rationale":"contain the office","route":"escalate",
  "scenario":"R3-pivot","tier":"reference"}'
# {"id":"t1", ..., "state":"pending", ...}

curl -s -X POST $HQ/v1/command/t1/approve -d '{"approver":"ai"}'
# {"error":"not a human approver: \"ai\""}

curl -s -X POST $HQ/v1/command/t1/approve -d '{"approver":"general-vincent","note":"office only"}'
# {"id":"t1", ..., "state":"approved","approver":"general-vincent", ...}
```

To feed hq a whole captured run instead of posting events by hand, use
[`python -m bench emit`](cli.md#emit); to drive the board from a terminal, use
[`python -m bench general`](cli.md#general).
