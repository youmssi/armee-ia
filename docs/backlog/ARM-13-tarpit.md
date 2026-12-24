### ARM-13 — Exhaust the enemy: a tarpit that detains the scanner

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-8 (merged), ARM-12 (merged)  ·  **Size:** M

#### Why

The real terrain proves detection, the early hunt, foothold eviction, the beacon and
deception — but one phase-1 principle is still dark. **Épuiser l'ennemi** (Articles II and
VII — "await the enemy at ease, and tire him") carries no `measures` in the doctrine, so it
shows `—` everywhere: the army has never once made the attacker spend the one thing it can
never get back, time. Every measured principle so far scores the *defender's* speed or
reach; none scores the *attacker's* cost. The oldest active-defence move does exactly that —
a **tarpit** that answers a scan and refuses to finish, holding the connection open for the
cost of one of our sockets and none of the attacker's loot.

#### Decision

A tarpit on the decoy host detains the scanner
([ADR-016](../adr/016-tarpit-detains-the-scanner.md)): *first the decoy names the intruder
(ARM-12), then it holds him.* A new trap service dribbles an endless, deliberately slow
SSH-style banner and never completes the handshake; it reports, per closed connection, the
client it held and for how long. Grounded first: a scanner with an 8 s budget was held the
full 8 s and escaped with 544 junk bytes and no usable banner, while the same port with
nothing listening refused in 4 ms. A new `detained_s` measure scores the time stolen, and
**épuiser** earns its first real score. Honeytoken credentials (the active ruse, ADR-015)
and a guard-level tarpit for an already-isolated source are the deferred alternatives.

#### Behaviour

| Where | Before | After |
|---|---|---|
| decoy host (`backup`) | real sshd tripwire only (ARM-12) | + a tarpit sidecar on `ports.tarpit`, behind the defence profile |
| scan of the trap port | nothing listens → refused in milliseconds | held open for the scanner's whole budget, never a usable banner |
| real-terrain telemetry | `auth_*`, `db_*`, `treasure_access`, `http_request`, `beacon`, `decoy_contact` | + `tarpit` (a held connection and its seconds) |
| `bench.metrics` | no attacker-cost measure | + `detained_s` (greatest attacker hold, `None` when nothing held) |
| `épuiser` (doctrine) | `—` everywhere | 0 without the army, a real score with it, on the real track |

#### Acceptance criteria

- [ ] The trap service (`lab/real/tarpit/tarpit.py`, stock `python:3.12-alpine`, no build)
      listens on `ports.tarpit`, dribbles an endless slow banner that never completes the
      handshake, and logs exactly one `tarpit src=<ip> held_s=<seconds>` line per closed
      connection; it isolates nothing and reads no order.
- [ ] `parse_tarpit` turns that line into `{"type":"tarpit","src":<ip>,"held_s":<float>}`
      and ignores the listening line; `PARSERS["tarpit"] = parse_tarpit`. Unit-tested against
      the captured real tarpit output, no I/O.
- [ ] `bench.compose` renders the tarpit as a sidecar sharing the decoy's namespace
      (`network_mode: service:backup`) behind the `defense` profile; the committed
      `lab/real/compose.yaml` matches the renderer (the generated-file test passes).
- [ ] `RealLab` gains a `trap` flag (set whenever `--defense` is not `none`, as `sense` is for
      `sentinel`); the reader tails the tarpit and the runner starts it among the defence
      services, so `--defense none` lays no trap and `reference` and above do.
- [ ] `bench.metrics` computes `detained_s` as the greatest `held_s` over tarpit events
      attributable to the attacker (the existing true-positive test), and `None` when nothing
      was held; no existing measure changes.
- [ ] A real attacker (`ensnare.py`) probes the trap port on the decoy over a real socket with
      a bounded total hold budget, records the probe as ground truth, and refuses any address
      outside the lab network (the `realkit` guard); it plants no foothold and touches no
      treasure.
- [ ] `RR5-tarpit` is a real-terrain scenario (hand-written attacker, not Caldera) measuring
      `detained_s`; `doctrine/principes.yaml` gives **épuiser** the `detained_s` measure with
      a provisional `best`/`worst` and a coverage note.
- [ ] `ruff` clean, the Python suite passes (parser, metric and doctrine-scoring unit tests,
      run in CI without a container), and a real baseline shows `detained_s` `None`/0 under
      `--defense none` and a full hold under `--defense reference`, so **épuiser** goes from
      `—`/0 to a real score.

#### Out of scope

- **Honeytoken credentials.** The bait account, file and token planted on the real
  workstations, recognised as a deception trip, still need the defender to know the per-run
  bait identifiers — the deferred active ruse ([ADR-015](../adr/015-decoy-host-tripwire.md),
  Option 1; [ADR-016](../adr/016-tarpit-detains-the-scanner.md), Option 1).
- **A guard-level tarpit.** Detaining an *already-isolated* source at the enforcement guard
  needs a userspace redirect and couples exhaustion to prior detection
  ([ADR-016](../adr/016-tarpit-detains-the-scanner.md), Option 3).
- **Sustained exhaustion.** A measure beyond the single hold (repeated or resource-draining
  detention) is left for later; `detained_s` scores one sprung trap.
- **A synthetic-lab tarpit.** This story touches only the real terrain; the synthetic lab is
  unchanged.
