### ARM-89 — the intruder's archetype in hq's fleet view (Arc A follow-up)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-79 (archetype), ARM-57 (fleet roll-up), ADR-028 — merged  ·  **Size:** S

#### Why

ARM-79 named each run's intruder, soldier or scout, and badged it in the console's runs table. The
général's battlefield view (hq's fleet roll-up) still did not say whom the army faced. ADR-028 and
ARM-79 left this as a follow-up.

#### Decision

The bench names the archetype (`bench/implant.py`, the one rule) and sends it with the run's
finish; hq only keeps a known value (`soldat`, `eclaireur`), persists it with the finish, shows it
on the run summary and counts it in the fleet roll-up. The console's fleet view shows an "intrus"
row; the archetype labels now live once in `console/src/lib/episode.ts` for the runs table and the
fleet view.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `POST /v1/runs/{id}/finish` | `measures` | `measures` and `archetype` |
| `GET /v1/runs/{id}/summary` | no archetype | `archetype` when the run faced an implant |
| `GET /v1/summary` | no archetype | `byArchetype` |
| console fleet view | verdict, scenario, defence | + "intrus : soldat 1 · éclaireur 2" |

#### Acceptance criteria

- [x] A finished run carries its archetype; an unknown one is dropped.
- [x] The fleet counts finished runs by archetype; a run with no implant is not counted.
- [x] The archetype survives an hq restart (file store).
- [x] `emit` sends the archetype the bench names from the footprint.
- [x] The console fleet view shows the intruders, and no row when none was faced.

#### Checks and proof

- `go vet`, `gofmt`, `go test ./...`; `ruff check`, `ruff format --check`, `pytest` (280);
  console `npm run lint`, `npm test` (55), `npm run build`.
- End to end: hq fed five committed real-terrain captures with `python -m bench emit` (RR2, RR3,
  RR6 under none and sentinel): `byArchetype` = soldat 1, éclaireur 2; the RR6 run's summary says
  `eclaireur`.
- Not checked: a screenshot of the console fleet view (no browser in this environment).
