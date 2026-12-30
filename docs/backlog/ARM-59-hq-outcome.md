### ARM-59 — the outcome reaches hq: the général sees how a run ended

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-44 (emit), ARM-47 (FileStore), ARM-55 (per-run summary)  ·  **Size:** S  ·
**Theme:** [vision §1](../vision/README.md) — the command hierarchy; the général judges outcomes, not noise

#### Why

The général's roll-up (ARM-55) counts a run's *events* — 113 auth_fail, 16 decoy_contact. That is
the shape of the fight, but not its verdict: did the treasure hold? was the intruder caught? A
commander judges by outcome. The bench already computes those measures for every run; until now
they stopped at the episode file and never reached the live surface. This carries them through.

#### What

- **`finish` carries the outcome.** `POST /v1/runs/{id}/finish` now accepts an optional body
  `{"measures": {...}}`. An empty body still finishes the run, with no measures — backward
  compatible.
- **hq holds and serves it.** `Run` gains a `measures` field set at `Finish`; `GET
  /v1/runs/{id}/summary` returns it as `measures` (omitted until the run finishes).
- **It survives a restart.** The FileStore's finish record (`k:"st"`) carries the measures, so
  `LoadAll` restores them — a reloaded run still knows how it ended, consistent with ADR-047's
  file-backed design.
- **`bench emit` ships it.** The emitter's `finish()` sends the captured episode's `measures`, so
  replaying any episode onto hq carries its verdict with it.

#### Behaviour (proven on the R3b-adaptive capture)

```
GET /v1/runs/none-R3b-adaptive/summary
  → measures: { treasure_intact: 1, attack_succeeded: 0, detected: 0, ... }
```

The adaptive adversary looted ws1 but the treasure held (segmentation) — and the général now
reads that verdict directly. Proven to **survive a real hq restart**: emit, kill the binary,
restart over the same `HQ_DATA_DIR`, and the summary still reports `treasure_intact: 1` with all
144 events reloaded.

#### Acceptance

- `hq/hub_test.go::TestFinishCarriesMeasuresIntoTheSummary` and
  `hq/store_test.go::TestMeasuresSurviveReload`. `go test ./hq/...`, `gofmt`, `go vet` clean.
- `pytest` 192 (unchanged — emit has no new unit test; proven live), `ruff` clean.

#### Scope / not yet

- No new ADR: extends ADR-025/047.
- The console does not yet *render* the outcome on the command view — that is the next brick
  (ARM-60): a verdict line (treasure held / breach / caught) beside the event roll-up.
- A fleet-wide outcome tally (how many runs held the treasure, across the battlefield) builds on
  this, once the console surfaces the per-run verdict.
