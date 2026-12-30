# ADR-025: hq streams run events live over SSE

- **Status:** accepted
- **Date:** 2026-12-30
- **Story:** ARM-43 (substrate); console wiring and persistence in later stories

## Context

The console shows runs by reading committed artefacts — `episodes/*.json` and the
competency snapshot — so it can only *replay* captured runs, never show one as it
happens. The vision is a headquarters the operator watches live: the attacker's
beam moving across the terrain while the run unfolds. That needs a surface on
`hq` (the Go core, [ADR-002](002-hq-modular-monolith.md)) that emits run events as
they occur, and a transport the browser can consume.

This ADR decides the transport and the first, smallest real implementation. It
does **not** build the full modular monolith, its database, or NATS — those come
as the epic progresses; it commits to the seam they will plug into.

## Options considered

1. **WebSocket.** Full duplex. Cons: the console only ever *reads* the stream;
   duplex buys nothing here, and WS adds its own framing, ping/pong and proxy
   edge-cases for no gain.
2. **Long-poll / repeated GET.** Simple, but either laggy or chatty, and it
   reinvents resumption badly.
3. **Server-Sent Events (chosen).** One `GET` that stays open and emits
   `text/event-stream`. It is one-way (server → browser), which is exactly the
   shape of the need; it rides plain HTTP/1.1 and HTTP/2 through ordinary proxies;
   the browser has `EventSource` built in; and it reconnects on its own. The cost
   is no client→server channel on the same connection, which we do not need —
   agents and the bench *write* events through a separate `POST`.

## Decision

Option 3. `hq` exposes, under the versioned `/v1` base path:

- `GET /v1/healthz` — liveness.
- `GET /v1/runs` — the runs hq knows, newest last, each with its scenario,
  defense, status (`running` / `done`) and event count.
- `POST /v1/runs/{id}/events` — ingest one event (the same flat JSON the bench
  writes into an episode). The run is created on first sight; `scenario` and
  `defense` come from the query string.
- `POST /v1/runs/{id}/finish` — mark the run done.
- `GET /v1/runs/{id}/stream` — **SSE**: the events seen so far first (so a client
  that joins late is not blind), then each new event as it arrives, until the run
  finishes or the client disconnects.

The join is **replay-then-live, captured atomically**: a subscriber snapshots the
events so far and registers for new ones under one lock, so it neither misses nor
duplicates an event across the seam. A subscriber that falls too far behind drops
events rather than blocking the producer.

This first cut keeps runs **in memory**. That is deliberate: it is a real,
runnable surface we can test and watch today, and it fixes the contract (the
routes, the event shape, replay-then-live) that persistence and NATS will later
sit behind without changing it.

## Consequences

- The console gains a live data source with the **committed snapshot and episodes
  as its offline fallback** — the static view keeps working when `hq` is not
  running, which also keeps the drift-guarded snapshot meaningful.
- In-memory means run history is lost on restart and does not span replicas. A
  later story adds persistence (one Postgres schema, per the module rules) and a
  bus (NATS JetStream) behind the same routes.
- The bench becomes a client of this surface in a later story (emit events to
  `hq` as it executes, not only write an episode at the end).
- hq stays dependency-free for now (standard library only): `net/http` with Go
  1.22+ method-and-path routing, no framework.
