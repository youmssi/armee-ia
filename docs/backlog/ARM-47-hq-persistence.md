### ARM-47 — hq persists runs so history survives a restart

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-43 (hq hub)  ·  **Size:** M  ·
**Epic:** hq live stream

#### Why

hq kept runs in memory, so a restart lost all history. [ADR-025](../adr/025-hq-live-stream.md)
fixed the routes and the replay-then-live contract precisely so persistence could slot
in behind them. This adds file-backed persistence — the smallest real durability, no new
infrastructure — keeping the in-memory hub as the hot path.

#### What

- A `Store` interface (`CreateRun` / `AppendEvent` / `FinishRun` / `LoadAll`) and a
  `FileStore`: one append-only JSONL file per run under a directory, each line a record
  (meta header, event, or finish marker). Reloading replays the file back into a run.
- The hub takes an optional store: `NewHubWithStore` preloads the runs it holds, and new
  runs, events and finishes are persisted write-through (best-effort — a persist error is
  logged, never blocks the stream). The pure in-memory `NewHub` is unchanged.
- `cmd/hq` uses the store when `HQ_DATA_DIR` is set; without it hq stays in-memory.
- Run ids are checked so a crafted id cannot escape the data directory.

#### Behaviour

- Emit a run into hq with `HQ_DATA_DIR` set, restart the binary, and `GET /v1/runs` still
  lists the run with its events and status; its stream replays the persisted events.

#### Acceptance

- Go tests: store round-trip (meta + events verbatim + done status), unsafe-id rejection,
  hub reload (a new hub over the same store sees the run and replays it). `go test`,
  `go vet`, `gofmt` clean.
- Real proof: emit 60 events, kill hq, restart it on the same dir, and see the run and its
  events restored (captured in the PR).

#### Scope / not yet

- File-backed, single node. A database and the bus (NATS) sit behind the same `Store` /
  routes later (ADR-002). No retention/compaction yet.

#### Next

- Postgres + NATS behind the Store and routes; retention for old runs.
