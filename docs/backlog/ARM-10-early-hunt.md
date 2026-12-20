### ARM-10 — Early hunt: catch the foothold's recon before it pivots

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-8 (merged), ARM-8b (merged), ARM-9 (merged)  ·  **Size:** M

#### Why

The vanguard (ARM-9) evicts a compromised foothold, but only once the defender has named
it — and today that only happens on the bad-token pivot, when the intruder has already
reached the treasure and begun its lateral move. So `isolated_before_move` reads 0 and the
doctrine's **Le Ciel** (timing) — the measured principle the last report flagged as the
weakest, the priority for this version — stays low. A real intrusion scans before it
pivots: the Caldera kill chain's first act is an unauthenticated connect to the treasure's
port. If the army reads that, it can name and evict the foothold *before* the move.

#### Decision

An unauthenticated connection to the treasure is a hunt signal
([ADR-013](../adr/013-treasure-probe-hunt.md)). On the real PostgreSQL a bare TCP connect
(the recon probe) logs one line — `connection received` — and nothing more, while a real
login logs `connection received` and then, under the **same backend pid**, `connection
authorized` or `password authentication failed`. So the reference defender carries the pid,
holds each connection pending, and raises a `treasure_probe` for any pid still unauthenticated
after a short grace window — isolating the source and naming the host that owns it, the same
decision the pivot would trigger, taken a step earlier. Correlating by pid keeps it
false-alert-safe: a client that authenticates is never flagged.

#### Behaviour

| Where | Before | After |
|---|---|---|
| real PostgreSQL telemetry | `db_auth_fail`, `treasure_access` | + `db_connection` (carries the backend pid) |
| reference defender | isolates on the bad-token pivot | + isolates on an unauthenticated treasure probe, before the pivot |
| `isolated_before_move` (real Caldera) | 0 — named on the move | 1 — named at recon, before the move |
| `Le Ciel` (doctrine) | low on the Caldera track | rises (earlier, faster isolation) |
| `--defense vanguard` | evicts on the pivot | evicts at recon, before the foothold pivots |

#### Acceptance criteria

- [ ] `parse_postgres` emits a `db_connection` event carrying the client address and the
      backend pid on `connection received`, and carries that pid on `db_auth_fail` and
      `treasure_access`. A local connection (the health check) is still ignored.
- [ ] The reference defender holds each connection pending by pid, clears it when that pid
      authenticates (either outcome), and raises `treasure_probe` for a pid still pending
      after `DEFENDER_PROBE_GRACE_S` — isolating the source and `owner_of` host.
- [ ] A connection that authenticates within the grace window (legitimate client *or* the
      bad-token pivot) raises **no** `treasure_probe`: the probe rule is false-alert-safe,
      and the existing bad-token rule still fires on the pivot.
- [ ] On the real Caldera track the recon probe is detected before the pivot, so
      `isolated_before_move` reads 1 (it read 0 under ARM-9) and `Le Ciel` rises; no other
      principle's score regresses.
- [ ] The signal is real-terrain only (the synthetic gate emits no `db_connection`, so it
      is unchanged); `DEFENDER_PROBE_GRACE_S` is documented in `.env.example` and injected
      into both defenders; both committed compose files match the generator.
- [ ] `ruff` clean, the Python suite passes (new parser and defender unit tests, run in CI
      without a container), and a real baseline under `--defense vanguard` records
      `isolated_before_move = 1` with the treasure still intact.

#### Out of scope

- **Beacon / C2 detection.** Hunting the agent's command-and-control rather than its touch
  of the treasure needs a network sensor (`patrol`), a later phase.
- **False-alert measurement under real benign database load.** The real terrain has no
  legitimate database client yet; measuring the probe rule against benign traffic comes with
  the benign-traffic emulator.
- **A synthetic probe signal.** The synthetic port-scan rule (`port_probe`) is unchanged;
  this hunt is the treasure's unauthenticated connection on the real terrain.
