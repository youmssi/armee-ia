### ARM-82 — hq holds the général's board: the real approve/reject buttons' backend (Arc B)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-75 (the gate), ARM-81 (the desk), ADR-029, ADR-025 (hq live surface)  ·
**Size:** S

#### Why

ARM-81 made the console desk **render** the gate. The owner wants the **real buttons** — a général
who actually approves or rejects. That needs a backend that owns the decision state; the static
snapshot cannot change. hq is that backend (ADR-025): it already holds the runs and their roll-up.

#### What

- **`hq/command.go`** — hq holds the général's board (in memory, the established hq pattern): a set
  of proposals with their state. `SetCommand` seeds the drafted proposals (the bench posts them);
  `Command` reads the board with the autopilot/awaiting tallies; `Decide` records a human général's
  approval or rejection of an **escalated** proposal — and enforces the gate's governance rule
  server-side: a **machine approver** (`engine`/`ai`/`autopilot`/empty) is refused, so the AI never
  authorises its own draft (the same rule as `bench/command.py`, now on the command server).
- **Endpoints** (`hq/server.go`): `GET /v1/command`, `POST /v1/command` (seed), and
  `POST /v1/command/{id}/approve` · `/reject` (`{approver, note}`). CORS now answers the preflight
  for the console's POSTs.

#### Acceptance

- Red-first (`hq/command_test.go`, `hq/server_test.go`): seed then read the board; a human général
  approves an escalated proposal and the awaiting tally drops; a machine approver is refused (400);
  an autopilot proposal is not the général's to decide; a rejection records its reason.
- `gofmt` + `go vet` + `go test ./hq/` + `go build ./...` clean (hq has no CI job; verified locally,
  as for the earlier hq stories).

#### Scope / not yet

- The console buttons that call `/approve` · `/reject` live and the per-run after-action report on a
  decision are the **immediate follow-up** (the desk reads from hq, the général clicks).
- Decisions are in memory, like hq's first cut (ADR-025); persistence to the Store is a follow-up.
- No new attack, no new network.
