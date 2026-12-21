# ADR-016: A tarpit detains the scanner to exhaust the enemy

- **Status:** accepted
- **Date:** 2026-12-21
- **Story:** ARM-13

## Context

The real terrain (ARM-8) now proves detection, the early hunt, foothold eviction, the
beacon and deception. One phase-1 principle is still dark: **Épuiser l'ennemi** (Articles II
and VII) — "await the enemy at ease, and tire him; await him well-fed, and starve him", and
the warning of Article II that a prolonged campaign ruins the one who wages it. In the
doctrine it carries no `measures`, so every track shows it as `—`: the army has never once
made the attacker spend what it cannot get back — time.

Every other measured principle scores the *defender's* speed or reach. None scores the
*attacker's* cost. Yet the cheapest, oldest active-defence move is exactly that: a **tarpit**
— a trap that answers a scan and then refuses to ever finish, holding the connection open
and dribbling just enough to keep a client waiting. It enforces nothing and reveals nothing
of ours; it simply steals the scanner's time. The topology already reserves ground for it:
`ports.sensors` lists trap ports (21/23/445/3389) no real service uses, and the decoy host
`backup` already carries the army's other trap — its sshd tripwire (ADR-015). A tarpit on
the decoy is the natural next trap: *first the decoy names the intruder, then it holds him.*

Grounded before deciding. A minimal slow-banner tarpit (one `SSH-2.0-…` line every 0.5 s,
never completing the handshake) was run and probed by two kinds of scanner:

```
# a disciplined scanner with an 8 s total budget:
scanner answered=True, held 8.001s, 544 junk bytes, no usable banner
# the same port with nothing listening (the "none" tier):
refused in 0.004s -> not detained
```

and the tarpit's own stdout for the held connection:

```
tarpit listening on 0.0.0.0:2302 interval=0.5s
tarpit src=127.0.0.1 held_s=8.505
```

Two findings fixed the design. First, a *naive* scanner — one that sets a per-read timeout
and treats each trickled byte as progress — is held **forever**; only a scanner with a total
deadline escapes, and then only by spending its whole deadline. Either way the attacker's
time is gone: that is "épuiser l'ennemi", measured in seconds. Second, the honest, defender-
side observable is the tarpit's own close line, `tarpit src=<ip> held_s=<seconds>`; the
held time it reports runs about one dribble interval beyond the client's own deadline
(the server notices the close on its next write), which over-reports the detention by at
most `TARPIT_INTERVAL_S` — immaterial against a provisional `best` of 10 s, and stated here
rather than hidden.

## Options considered

1. **Honeytoken credentials (the active ruse).** Still the deferred ARM-12 follow-up
   (ADR-015, Option 1): plant bait credentials and treat their *use* as a trip. It deepens
   **tromperie**, which is already scored on the real track, and it still needs the defender
   to know per-run bait identifiers — the channel the reference defender deliberately lacks.
   It lights no new principle. Deferred again.
2. **A tarpit that detains the scanner (chosen).** A trap service on the decoy host, behind
   the defence profile, listening on a port the terrain runs no real service for. It answers
   a scan with an endless slow banner and holds the connection; it reports, per closed
   connection, the client and the seconds it held. A new measure `detained_s` scores the time
   stolen, and **épuiser** earns its first real score. The trap decides and enforces nothing,
   needs no secret, and no legitimate client ever reaches its port — so any hold is the
   intruder's, false-alert-free by construction.
3. **A guard that tarpits an already-isolated source.** Have the enforcement guard (ARM-7),
   instead of dropping an isolated source, hold its connections in a kernel-level tarpit.
   Faithful to "detain after detection", but nftables does not tarpit; it would need a
   userspace redirect on every guarded host, couples exhaustion to prior detection (so it
   could never catch the *first* scan, which is where a tarpit earns its keep), and reworks
   the guard. Deferred; revisit if post-isolation detention is ever wanted.

## Decision

Option 2. A new trap service, `lab/real/tarpit/tarpit.py`, run on the stock
`python:3.12-alpine` image (no build), rendered by `bench.compose` as a sidecar sharing the
decoy host's network namespace (`network_mode: service:backup`) and placed behind the
existing `defense` profile — so it comes up with the army and never under `--defense none`.
It listens on a new `ports.tarpit`, dribbles the endless banner, and logs one
`tarpit src=<ip> held_s=<seconds>` line per closed connection.

A new pure parser `parse_tarpit` in `bench.realterrain` turns that line into
`{"type":"tarpit","src":<ip>,"held_s":<float>}`, and `PARSERS["tarpit"] = parse_tarpit`.
The host-side reader tails the trap like any other service; a new `trap` flag on `RealLab`
(set whenever `--defense` is not `none`, exactly as `sense` is set for `sentinel`) adds the
trap to the tailed hosts and to the defence services started each run. `bench.metrics` gains
`detained_s` — the greatest `held_s` over tarpit events attributable to the attacker (the
same true-positive test the other measures use) — and `None` when nothing was held. The
doctrine gives **épuiser** one measure, `detained_s` (`best: 10.0`, `worst: 0.0`,
provisional). A new real scenario, `RR5-tarpit`, drives an attacker that probes the trap on
a bounded hold budget; `detained_s` joins its measures.

## Consequences

- **Épuiser is measured on the real terrain.** Without the army the trap is not laid, the
  scan is refused in milliseconds, and `detained_s` is `None` → **épuiser** 0; with the
  reference defender — the yardstick — the scan is held for its whole budget and **épuiser**
  earns a real score. A principle that scored the attacker's cost, not the defender's speed,
  joins the board.
- **False-alert safe by construction.** The trap port carries no legitimate traffic, so any
  held connection is the intruder's — the same reasoning as the decoy host. `connaitre`'s
  `false_alert_rate` is untouched: the tarpit raises no detection at all, it only holds.
- **The trap enforces and decides nothing.** It is not the guard and not the defender: it
  isolates no one and reads no order. It steals time, and reports how much. The reference
  defender, the guard mesh and every existing measure are unchanged.
- **Reuses the decoy host, adds no terrain host.** The sidecar shares `backup`'s namespace;
  the decoy's sshd tripwire (ADR-015) is untouched and still answers on the auth port. The
  two traps are independent: `RR4-decoy` springs the tripwire, `RR5-tarpit` springs the
  tarpit.
- **Real-terrain only, CI-safe.** The trap runs on the real track behind the defence profile;
  the synthetic lab is untouched. The slow banner adds a bounded hold (the attacker's budget)
  to a release run, never to CI.
- **Deferred.** Honeytoken credentials as the active ruse (Option 1); a guard-level tarpit
  for an already-isolated source (Option 3); and a sustained-exhaustion measure beyond the
  single hold (repeated or resource-draining detention). The `best`/`worst` of `detained_s`
  are provisional, to calibrate against the veteran and AI-adversary levels like every other
  threshold.
