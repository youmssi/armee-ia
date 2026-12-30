### ARM-62 — the battlefield verdict: fleet-wide outcomes in the général's view

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-57 (fleet view), ARM-59 (outcome through hq), ARM-60 (per-run verdict)  ·  **Size:** S  ·
**Theme:** [vision §1](../vision/README.md) — the command hierarchy; the général surveys outcomes

#### Why

The fleet view (ARM-57) counts the battlefield's runs by scenario and defense. ARM-59/60 gave
each run a verdict — treasure held, intruder seen, move contained. A général surveying the whole
front wants the *tally*: across every run, how many held the treasure? how often was the intruder
caught? This aggregates the per-run verdicts into one battlefield read.

#### What

- **hq** `Fleet()` now tallies the finished runs' outcomes: for each binary measure
  (`treasure_intact`, `detected`, `isolated_before_move`) an `Outcome{held, total}` — how many
  runs held it, out of how many carried it. A running run carries no measures, so it is not
  counted; a measure no run reported is absent (never a misleading 0/0). Served on `GET
  /v1/summary` as `outcomes`. A new `Run.Measures()` accessor returns a copy under the run lock.
- **console** `FleetRollup` leads its breakdowns with a **verdict** row of tiles — *Trésor tenu
  3/4*, *Intrus repéré 1/4*, *Mouvement contenu 1/4* — green when a majority of the runs that
  faced it held, red otherwise. `FleetSummary` gains the optional `outcomes` field.

#### Behaviour (proven live, 4 real episodes on hq)

Emitting `none-R3b-adaptive`, `none-R3-pivot`, `reference-R3-pivot`, `reference-V2-valid-accounts`
onto hq, the fleet verdict reads **Trésor tenu 2/4 · Intrus repéré 1/4 · Mouvement contenu 1/4**:
the reference defender held and detected on R3; the undefended runs lost the treasure or went
unseen. The général reads the front's outcome without opening a single run.

#### Acceptance

- `hq/hub_test.go::TestFleetTalliesOutcomesAcrossFinishedRuns` (held/total across finished runs; a
  running run and an unreported measure excluded). `go test ./hq/...`, `gofmt`, `go vet` clean.
- `console/src/components/FleetRollup.test.tsx::renders the battlefield verdict from the fleet
  outcomes`. `vitest` 45 → 46, `tsc` + `eslint` clean.
- Real proof: four episodes emitted to hq, the fleet verdict read on the console. Screenshot archived.

#### Scope / not yet

- No new ADR: extends ARM-57/59/60.
- The tally is over every run hq holds; a time- or label-scoped fleet verdict (this campaign, this
  night) would build on this once hq groups runs.
