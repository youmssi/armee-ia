### ARM-85 — the général's orders reach the guards: an approved isolation changes the packet filter (Arc B)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-84 (terminal général), ARM-7 / ARM-9 (guard), ADR-011, ADR-012 — merged  ·
**Size:** M

#### Why

ARM-84 let the général decide from the terminal, but a decided order was only recorded. The
promise of the army is that it acts: an approved order must reach the guards.

#### Decision

[ADR-031](../adr/031-general-orders-reach-the-guards.md): orders name a host or zone target; the
général writes its own isolation order (`command.json`) beside the defender's; each guard enforces
both.

#### Behaviour

| Where | Before | After |
|---|---|---|
| strategy item | `isolate-zone` | `isolate-zone:office` (target checked against the topology) |
| prompt | the order's name | the order and the hosts the guards would cut off |
| an order that runs | recorded on hq | recorded on hq **and** added to `command.json` |
| guard | enforces `isolated.json` | enforces `isolated.json` ∪ `command.json` (`GUARD_COMMAND_FILE`) |

#### Acceptance criteria

- [x] An order that needs a target without one, with an unknown one, or with one it does not take
  is dropped and reported.
- [x] Containing a host isolates the host and its addresses; isolating a zone isolates every host
  in it; a report gives the guards nothing (`isolation_for`).
- [x] The command file keeps every order given, written whole (`CommandFile`).
- [x] A reflex reaches the guards at once; an escalated order only once approved; a failed write is
  reported "non exécuté".
- [x] The board and the prompt name the target; the prompt lists the hosts that would be cut off.
- [x] Guard (Rust): the command order adds to the defender's; reconcile enforces both files.

#### Checks and proof

- `ruff check`, `ruff format --check`, `pytest` (261); `cargo fmt --check`, `cargo clippy -D
  warnings`, `cargo test` (17 guard tests); `lab/real/compose.yaml` regenerated.
- Real guard, real nftables, each guard in its own network namespace (`unshare --net`), the
  général run from the terminal against a real hq:
  - `contain-foothold:ws2` on autopilot → guards on db and ws1 drop `ip saddr { 10.66.2.22,
    10.66.3.22 }`; `isolate-zone:office` rejected at the prompt → nothing added.
  - `isolate-zone:vault` approved → db and ws2 are quarantined (input and output dropped).
- Not run: the full docker real terrain. Its images could not be built in this environment
  (the Debian package mirror is not reachable), so the run with the real services is still to do
  on a machine that can build them.

#### Out of scope

- Lifting an isolation (a release order) — next story.
- Carrying orders over hq and the signed contract instead of a file.
