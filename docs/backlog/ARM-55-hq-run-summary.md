### ARM-55 — the général's roll-up: a per-run summary in hq

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-43 (hq live-stream), ARM-47/48 (persistence, retention)  ·  **Size:** S  ·
**Theme:** [vision §1](../vision/README.md) — the command view / the army's hierarchy

#### Why

hq streams every raw event, which is right for watching a run unfold but wrong for *surveying*
it. The général does not read every line — they want the shape of a run at a glance: where the
activity landed, what kind it was. A brute-force is "ws2 took 40 auth_fail, then one auth_ok";
the operator should see that without scrolling the stream.

#### What

- `Run.Summary()` rolls the run's events up `byType` (auth_ok, auth_fail, treasure_read, ...)
  and `byHost`, on top of the existing `RunInfo`. Events that do not parse, or carry no
  type/host, count only in the total.
- `GET /v1/runs/{id}/summary` returns it; a 404 for an unknown run, like the other run routes.

#### Behaviour

- A brute-force-shaped run → `byType {auth_fail: N, auth_ok: 1, treasure_read: 1}`,
  `byHost {ws2: N+1, backup: 1}`: the hammered host and the breach stand out immediately.

#### Acceptance

- Go tests: `Summary` rolls up by type and host through the HTTP endpoint; an unknown run is
  404. `gofmt`, `go vet`, `go test ./hq/...` clean.
- Real proof: hq run locally, fed a brute-force-shaped run, the summary endpoint returns the
  breakdown.

#### Scope / not yet

- No ADR — this extends the hq live-stream epic (ADR-025).
- The console *command view* that renders this roll-up across runs is the next story (ARM-56),
  verifiable here against a locally-run hq.
