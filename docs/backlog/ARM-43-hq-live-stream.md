### ARM-43 — hq live surface: the SSE run-event stream

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ADR-002 (hq), ADR-021 (episode shape)  ·  **Size:** M  ·
**Epic:** hq live stream

#### Why

The console can only replay captured runs — it reads committed `episodes/*.json`.
The vision is to watch a run *as it happens*. This story bootstraps the real `hq`
(Go) and its live surface: the smallest runnable, tested foundation the rest of the
epic plugs into. [ADR-025](../adr/025-hq-live-stream.md) decides the transport (SSE).

#### What

- A root `go.mod` (`github.com/youmssi/armee-ia`) and a `hq/` package — the first
  Go code of the headquarters.
- An in-memory run hub: ensure a run on first sight, append events, finish it, list
  runs; subscribe snapshots the events so far and follows new ones atomically.
- An HTTP server (stdlib only) under `/v1`: `healthz`, `GET /runs`,
  `POST /runs/{id}/events`, `POST /runs/{id}/finish`, and `GET /runs/{id}/stream`
  (SSE — replay then live).
- `cmd/hq` to run it.

#### Behaviour

- A subscriber that joins mid-run receives the events so far, then each new event as
  it is posted, in order, until the run finishes or it disconnects. An unknown run
  streams a 404. A finished run replays its events and ends.

#### Acceptance

- `go test ./hq/...`, `go vet ./hq/...`, `gofmt -l hq/` all clean.
- Real proof: build + run the binary, tail the SSE stream while posting real episode
  events live, and see replay-then-live in order (captured in the story's PR).

#### Scope / not yet

- In memory only — no persistence, no NATS, no auth (ADR-025 fixes the contract they
  will sit behind). The bench does not yet emit to hq, and the console does not yet
  consume it; those are the next stories of the epic.

#### Next

- Wire the console to the stream (live map driven by `EventSource`, snapshot as the
  offline fallback); then the bench emits events to hq as it runs; then persistence.
