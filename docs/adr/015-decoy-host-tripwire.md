# ADR-015: Any contact with the decoy host is a deception tripwire

- **Status:** accepted
- **Date:** 2026-12-20
- **Story:** ARM-12

## Context

The real terrain (ARM-8) proves detection, the early hunt, foothold eviction and the
beacon. It does **not** test deception. The doctrine's **Toute guerre repose sur la
tromperie** (Article I) is scored by `deception_detected`, and on the real track it shows
`—`: `scenarios-real.yaml` says so in as many words — "the real terrain does not test
deception yet (no real decoys)". Yet two things are already in place and waiting:

- the topology carries a host, `backup`, with `role: decoy` — built from the workstation
  image (a real OpenSSH server) but given no account by any scenario and depended on by no
  service, so no legitimate traffic ever reaches it;
- the reference defender already has a `decoy_contact` rule whose own comment reasons "a
  decoy has no legitimate traffic, so the first contact is enough", and `bench.metrics`
  already turns a true-positive decoy isolation into `deception_detected`.

What is missing is only the **signal**. The host-side reader parses the decoy's sshd log
with the plain workstation parser, which recognises only `Accepted`/`Failed password`
lines — a login. But the whole point of a decoy is that it is tripped *before* a login, at
the intruder's discovery sweep, by the mere fact of being touched. The synthetic lab
(ARM-6) emits a `decoy_contact` from its imitation decoy service; the real terrain emits
nothing of the kind.

Captured from the real `backup` sshd (`sshd -D -e`, OpenSSH 9.2p1) while the attacker
(`10.66.2.66`) merely probed it:

```
Connection closed by 10.66.2.66 port 46938
Invalid user intruder from 10.66.2.66 port 46954
Failed password for invalid user intruder from 10.66.2.66 port 46954 ssh2
Connection closed by invalid user intruder 10.66.2.66 port 46954 [preauth]
```

Even a bare TCP connect that never authenticates — a service-discovery probe — produces a
line that names the client (`Connection closed by <ip> port <p>`). On a host that should
see no traffic at all, that first line is the tripwire.

## Options considered

1. **Honeytoken credentials.** The run's world already plants bait on the *real*
   workstations: a bait account, a bait file (`backup_credentials.txt`) holding a decoy db
   token, and that token in the treasure's `decoy_tokens`. A login as the bait account, or
   a treasure connection with the bait token, is a honeytoken trip. It is faithful and
   valuable, but the trip is indistinguishable from ordinary auth unless the defender is
   told the per-run bait identifiers — secrets that live in `world.json`. That means
   threading per-run secrets into the telemetry reader or the defender, a channel the
   reference defender deliberately does not have, and one that would carry the bait list
   into the decision path. Deferred as the "active ruse".
2. **The decoy host as a tripwire (chosen).** `backup` carries no legitimate traffic by
   construction — no scenario seeds a user on it, no service depends on it. So *any* contact
   with its sshd, down to a preauth connect, is hostile. The host-side reader reads the
   decoy's log with a dedicated parser that turns any contact line naming a client address
   into the same `decoy_contact{src}` event the synthetic decoy emits and the defender
   already consumes. No secrets, no new decision logic, and it trips at the earliest
   phase — discovery — before the intruder holds anything.
3. **A connection sensor on the decoy (a patrol-style sidecar).** More faithful for a
   silent scan that opens no TCP connection at all (a SYN-only or UDP sweep), which sshd
   would not log. But sshd's own preauth logging already names any client that opens a
   connection, which is all a decoy whose every byte is hostile needs. Deferred to the
   patrol line (ADR-014) if a silent-scan decoy is ever required.

## Decision

Option 2. A new pure parser `parse_decoy` in `bench.realterrain`, and
`PARSERS["decoy"] = parse_decoy` in place of the workstation parser the decoy role carried
as a placeholder. It extracts the client IPv4 that follows `from ` or `by [invalid user …] `
— the two forms OpenSSH uses before a client address in a contact line — and rejects
`0.0.0.0` (the `Server listening on 0.0.0.0` startup line). Any such line becomes
`{"type": "decoy_contact", "src": <ip>}`. Because the decoy has no legitimate traffic,
matching those contact forms is safe: the first one is the intruder.

The reference defender is unchanged — its existing `decoy_contact` rule isolates the source
on first contact (and the relaying foothold, when the source resolves to one of our
machines). `bench.metrics.deception_detected` is unchanged. A new real scenario,
`RR4-decoy`, drives an attacker discovery sweep across the office network; the sweep's
probe of `backup` springs the tripwire at discovery. `deception_detected` joins that
scenario's measures, and **tromperie** leaves `—` for a real score on the real track.

## Consequences

- **Tromperie is measured on the real terrain.** Without the army the decoy contact is seen
  but nobody acts (`deception_detected` 0); with the reference defender — the yardstick —
  the first contact is isolated (`deception_detected` 1). The `scenarios-real.yaml` note is
  updated: the real terrain now exercises deception through the decoy host; honeytoken
  credentials remain the deferred "active ruse".
- **False-alert safe by construction.** The decoy carries no legitimate traffic, so a
  contact is near-certain to be the intruder — the same reasoning the synthetic
  `decoy_contact` rule already states. `connaitre`'s `false_alert_rate` stays honest: the
  decoy adds a true positive, never a false one.
- **The decoy senses nothing itself.** It is an ordinary host; the signal is its own sshd
  log, read by the host-side reader. No new agent, no capability, no change to the decoy
  image — only which parser reads its role.
- **Earliest possible warning.** The tripwire springs at the discovery sweep, before the
  intruder has a foothold — the plainest expression of "all warfare is based on deception":
  the enemy reveals himself the moment he reaches for the bait.
- **Real-terrain only.** The synthetic lab has its own decoy (ARM-6) and is untouched; CI is
  unchanged. The new scenario is release-independent (it drives the hand-written attacker,
  not Caldera), so it runs on the ordinary real-terrain track.
- **Deferred.** Honeytoken credentials as an active ruse (Option 1), needing the defender to
  know per-run bait identifiers; and a connection-level decoy sensor (Option 3) for a scan
  that opens no TCP connection. Revisit when a decoy must catch a silent sweep or when the
  bait must be a credential rather than a whole host.
