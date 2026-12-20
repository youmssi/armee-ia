### ARM-12 — Deception on the real terrain: the decoy host as a tripwire

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-6 (merged), ARM-8 (merged)  ·  **Size:** M

#### Why

The real terrain proves detection, the early hunt, foothold eviction and the beacon — but
not **deception**. The doctrine's **Toute guerre repose sur la tromperie** (Article I) is
scored by `deception_detected`, and on the real track it shows `—`: `scenarios-real.yaml`
says the real terrain "does not test deception yet (no real decoys)". Yet the topology
already carries a host, `backup`, with `role: decoy` — a real OpenSSH server no scenario
gives an account to and no service depends on, so no legitimate traffic ever reaches it —
and the reference defender already isolates on a `decoy_contact`, and the metric already
scores it. Only the signal is missing: the real terrain reads the decoy's log as if it were
an ordinary workstation, so it sees a login but never the thing that makes a decoy a decoy —
being touched at all, at the intruder's discovery sweep, before any login.

#### Decision

Any contact with the decoy host is a tripwire ([ADR-015](../adr/015-decoy-host-tripwire.md)).
Captured from the real `backup` sshd, even a bare discovery connect names the client
(`Connection closed by <ip> port <p>`). A new pure parser `parse_decoy` turns any such
contact line — the client IPv4 after `from ` or `by [invalid user …] `, never the
`0.0.0.0` listening line — into the same `decoy_contact{src}` event the synthetic decoy
emits and the defender already consumes, and `PARSERS["decoy"]` uses it in place of the
workstation parser it carried as a placeholder. The defender and the metric are unchanged. A
new `RR4-decoy` scenario drives an attacker discovery sweep of the office network; its probe
of `backup` springs the tripwire at discovery. Honeytoken credentials (bait account, bait
file, bait token — already planted on the real workstations) are the deferred "active ruse".

#### Behaviour

| Where | Before | After |
|---|---|---|
| decoy host (`backup`) log | read as a workstation (`auth_*` only) | read as a decoy: any contact → `decoy_contact` |
| real-terrain telemetry | `auth_*`, `db_*`, `treasure_access`, `http_request`, `beacon` | + `decoy_contact` (any touch of the decoy host) |
| reference defender | isolates on a decoy touch (never fired on real terrain) | the first real decoy contact is isolated, at discovery |
| `deception_detected` (real track) | `—` (never measured) | 0 without the army, 1 with it |
| `tromperie` (doctrine) | `—` on the real track | earns a real score on the real track |

#### Acceptance criteria

- [ ] `parse_decoy` turns any decoy-host contact line that names a client address into
      `{"type":"decoy_contact","src":<ip>}`, covering a preauth connect close, an invalid
      user, and a failed password; it ignores the `Server listening on 0.0.0.0` line and any
      line with no client address. Unit-tested against the captured real sshd lines, no I/O.
- [ ] `PARSERS["decoy"] = parse_decoy`, so the host-side reader attributes a decoy contact to
      the decoy host and stamps it on the ground truth's clock; the workstation, treasure, web
      and patrol parsers are unchanged.
- [ ] A real attacker discovery sweep (`discover.py`) probes the office hosts — including the
      decoy — over real sockets, records each probe as ground truth, and refuses any address
      outside the lab network (the `realkit` guard). It plants no foothold and touches no
      treasure.
- [ ] `RR4-decoy` is a real-terrain scenario (hand-written attacker, not Caldera) measuring
      `deception_detected` (plus `detected`, `false_alert_rate`, `isolation_time_s`); the
      `scenarios-real.yaml` header note is updated to say deception is now tested via the
      decoy host.
- [ ] The reference defender isolates the source on the first real `decoy_contact`; no
      existing rule changes, and probing the real workstations (not the decoy) raises nothing.
- [ ] The `tromperie` coverage note in `doctrine/principes.yaml` records that the real terrain
      now exercises deception via the decoy host (honeytoken credentials still to come).
- [ ] `ruff` clean, the Python suite passes (new parser, reader-attribution, defender and
      metric unit tests, run in CI without a container), and a real baseline shows
      `deception_detected` 0 under `--defense none` and 1 under `--defense reference`, the
      decoy named at the discovery sweep.

#### Out of scope

- **Honeytoken credentials.** The bait account, bait file and bait db token already planted on
  the real workstations, recognised as a deception trip, need the defender to know the
  per-run bait identifiers — a later story ([ADR-015](../adr/015-decoy-host-tripwire.md),
  Option 1).
- **A silent-scan decoy sensor.** A sweep that opens no TCP connection (SYN-only, UDP) leaves
  no sshd line; catching it needs a connection sensor on the decoy
  ([ADR-015](../adr/015-decoy-host-tripwire.md), Option 3).
- **A synthetic decoy change.** The synthetic lab already has its own decoy (ARM-6); this
  story touches only the real terrain.
- **The decoy enforcing or deciding anything.** The decoy only is touched; the reader senses,
  the defender decides, the guard enforces.
