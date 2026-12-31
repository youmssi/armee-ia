### ARM-103 — the guards converge on a reconciled target state, and a guard that comes back resynchronises

**Type:** fix  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-85 (orders reach the guards), ARM-87 (reactivity), ARM-88 (release
orders), ADR-031 — merged  ·
**Size:** M  ·  **Theme:** what the guards enforce is a function of the orders in force, never a pile of past writes

#### Why

The général's command file (`bench/general.CommandFile`, ADR-031) is a pile: an order adds its
sources and hosts to two sets, and a release subtracts its own (ARM-88). The file never records
*which order* put an address there. That loses information the moment two orders overlap:

- isolate the `vault` zone (it cuts `ws2` by its vault address), then release `ws2`: the release
  subtracts every `ws2` address, so `ws2` is open on the vault side while the zone order is still
  in force;
- contain `ws2`, isolate the `office` zone, then release the zone: `ws2`'s office address goes
  with it, though nobody lifted the containment.

The guard already reconciles its packet filter from the files on every tick (`reconcile_once`),
which is right. What is wrong is the thing it reconciles to. There is also no version: the file
carries `issued_at`, a timestamp, so a guard cannot tell it holds the latest order, nobody can see
which guard is behind, and a guard that cannot parse the file keeps its old rules silently. When
orders move from a shared file to hq and the signed channel (ADR-004), a guard that was cut off
will have missed changes; replaying deltas it never received is how drift starts.

#### Decision

- **A ledger of active orders is the source of truth.** The général keeps each order that may
  run as an entry: `id`, `order`, `target`, `basis`, `approver`, `issued_at`. A release names
  the entry (or entries) it ends; it does not subtract addresses.
- **The target state is a pure function of the ledger**: the union of `isolation_for` over the
  active entries. Nothing is ever subtracted from a running set, so overlap cannot open a hole.
- **The command file carries the whole target, with a generation.** It is written whole and
  atomically, as today, with a monotonic `generation` and a `digest` of the target added beside
  `sources`, `hosts` and `issued_at`. The added fields are additive: today's guard ignores them
  (its `Order` parser takes only `sources` and `hosts`), so the change rolls out without a flag
  day.
- **A guard converges to the full target and says which one.** Its `order_enforced` event gains
  `generation` and `digest`. A guard never applies a generation lower than the one it holds.
- **Resynchronisation is a full read, never a replay.** A guard that restarts, or whose read
  failed, or (later) whose hq link returns, reads the whole current target and reconciles to it.
  An unreadable file is reported as an event (`order_unreadable`) instead of only a log line; the
  rules in force stay in force (the guard never opens on an error).
- **Drift is visible.** The bench compares each guard's last enforced generation with the latest
  written one; a guard behind for longer than a budget is reported stale.
- **The defender's own file is untouched** (ADR-031): the général still never overrides a reflex.
- This amends ADR-031; the story records it as ADR-035.

#### Behaviour

| Where | Before | After |
|---|---|---|
| isolate `vault`, then release `ws2` | `ws2` open on the vault side | `ws2` stays cut on the vault side while the zone order is active |
| contain `ws2`, isolate `office`, release `office` | `ws2`'s office address reopened | `ws2` stays contained |
| `release-host:ws2` with two active orders on `ws2` | silently subtracts | the prompt lists the orders it would end and releases those; the target is recomputed |
| `/control/command.json` | `sources`, `hosts`, `issued_at` | the same, plus `generation`, `digest` |
| guard `order_enforced` event | `issued_at`, `reaction_s` | the same, plus `generation`, `digest` |
| guard restarted mid-session | reads the file (works by accident) | reads the full target, reports the generation it reached |
| guard reads a corrupt file | log line, old rules kept | `order_unreadable` event, old rules kept, stale until it reads a good target |

#### Acceptance criteria (each written as a failing test first)

- [ ] **Overlap, zone then host** (`tests/test_command_ledger.py`): isolate `vault`, release `ws2`
  → the target still holds `ws2`'s vault address.
- [ ] **Overlap, host then zone**: contain `ws2`, isolate `office`, release `office` → the target
  still holds every `ws2` address.
- [ ] **Pure target**: the target computed from a ledger is the same whatever order the entries
  were added in, and equals the union of `isolation_for` over the active entries (property test
  over random sequences of the catalogue's orders and the topology's targets).
- [ ] **Release by entry**: releasing an entry that is not active is reported and changes nothing;
  releasing all orders on a target is an explicit choice shown at the prompt.
- [ ] **Generation**: each write increases `generation` by one; the digest changes exactly when
  the target changes; a write that leaves the target the same still increments the generation.
- [ ] **Guard never goes back** (Rust, `agents/guard`): given generation 7 in force, reading
  generation 6 leaves the rules unchanged and reports it.
- [ ] **Guard reports what it enforces**: after a reconcile, the event carries the generation and
  digest it read before that reconcile (the stamp rule of ARM-87 holds).
- [ ] **Unreadable file**: a corrupt command file produces one `order_unreadable` event per
  distinct failure, and the packet filter in force is unchanged.
- [ ] **Old guard, new file**: today's `Order::parse` reads a file with the extra fields and
  enforces the same sources and hosts (compatibility test).
- [ ] **Staleness**: on a fixed event list, the bench names the guard whose last generation is
  behind the latest past the budget, and none when all are current.
- [ ] **Real terrain**: the two overlap sequences above, run through `bench general` with the
  scripted planner on the real lab, leave the expected packet filter on `ws2` (read back from the
  guard), and the PR attaches the transcript.
- [ ] `ruff`, `pytest`, `cargo fmt --check`, `cargo clippy -D warnings`, `cargo test` clean.

#### Tasks (in order, each red then green)

1. Write the two overlap tests and the property test against today's `CommandFile`; watch the
   overlap tests fail. Then add the ledger and the pure `target(ledger)` in `bench/general.py`,
   and make `CommandFile` write the target computed from the ledger.
2. Test release by entry and the prompt listing. Then change the release path of `run_turn` and
   `_prompt` to name the entries a release ends.
3. Test generation and digest. Then add both to the file body, written in the same atomic write.
4. Rust tests first: never apply a lower generation, report generation and digest, emit
   `order_unreadable`, read an old-shape file. Then extend `agents/guard/src/lib.rs`
   (`read_order`, `report_enforced`, `run`).
5. Test the staleness reduction on fixed events. Then add it next to `reactivity` and surface it
   in the `bench general` turn report.
6. Write ADR-035 (amends ADR-031: ledger, target state, generation, full-read resync).
7. Run the overlap sequences on the real terrain; attach the transcript; record the story.

#### Out of scope

- Moving the channel to hq and the signed contract (ADR-004); this story makes the state model
  the one that channel will carry, so the move later changes the transport only.
- The defender's own isolation file and its reflexes (ADR-011, ADR-012).
- Expiring orders on a timer: an order ends by a gated release, as today.
