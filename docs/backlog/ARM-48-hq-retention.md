### ARM-48 — hq retention: cap how many run files are kept

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-47 (hq persistence)  ·  **Size:** S  ·
**Epic:** hq live stream

#### Why

Persistence (ARM-47) writes one file per run, so an hq left running accumulates run
files without bound. Retention caps how many are kept: the oldest run is evicted — from
memory and disk — when a new run pushes past the cap.

#### What

- `Store` gains `Delete(id)`; `FileStore.Delete` removes a run's file (a missing file is
  not an error).
- The hub takes a `WithMaxRuns(n)` option. When a new run pushes the count past `n`, the
  oldest runs are evicted from the hub and their files deleted. `n <= 0` means unlimited
  (the default), so nothing changes unless retention is asked for.
- Retention is enforced both as runs arrive and once on load, so lowering the cap prunes
  old files on the next startup.
- `cmd/hq` reads `HQ_MAX_RUNS` (integer) alongside `HQ_DATA_DIR`.

#### Behaviour

- With `HQ_MAX_RUNS=2`, emitting three runs leaves only the two newest in `GET /v1/runs`
  and on disk; the oldest is gone, and stays gone across a restart.

#### Acceptance

- Go tests: eviction on a new run (oldest dropped from listing and disk), prune-on-load
  when the cap is lowered below the stored count, and `Delete` round-trip. `go test`,
  `go vet`, `gofmt` clean.
- Real proof: `HQ_MAX_RUNS=2`, emit three distinct episodes, see the oldest evicted and
  only the two newest survive — including after an hq restart (captured in the PR).

#### Scope / not yet

- Count-based, newest-wins. No age/size budget or compaction of a single long run's file;
  those can follow if a run's own event log needs bounding.

#### Next

- Postgres + NATS behind the same `Store` / routes (ADR-002).
