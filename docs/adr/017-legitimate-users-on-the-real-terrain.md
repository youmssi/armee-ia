# ADR-017: Legitimate users on the real terrain make the false-alert rate real

- **Status:** accepted
- **Date:** 2026-12-29
- **Story:** ARM-14

## Context

The real terrain (ARM-8) now proves detection, the early hunt, foothold eviction, the
beacon, deception and exhaustion. Every one of those measures the defender against the
*attacker*. But a defender is only half-judged by what it catches; the other half is what
it leaves alone. The doctrine already has the measure for that half — `false_alert_rate`,
scored into **Connaître l'ennemi et soi-même** — and the real scenarios already declare it.

It is, on the real terrain, a lie of omission. `false_alert_rate` is
`false_detections / detections`, where a detection is false when its source is neither the
attacker nor a compromised host. The real terrain carries **no legitimate traffic**: the
synthetic lab has always run a benign-user emulator (`lab/services/users.py`), but its real
counterpart was explicitly skipped —

```python
# The legitimate-user emulator ("users") has no real counterpart yet; the first
# real baseline measures the intrusion itself, without benign host noise.
```

So on the real track every detection is, by construction, against the attacker; the false
rate is a **vacuous zero**. The army "never raises a false alert" only because there is no
real employee it could wrongly isolate. That is the single most serious gap in the
measurement: we score the defender's aggression with nothing to punish it for overreach.

The reference defender's rules are tuned to the scripted kill chains, and some lean on
assumptions a real network would test: *password guessing* fires on repeated failures from
one source, *login-after-guessing* on a success that follows enough failures. A real
employee who fumbles their password once and then logs in is the everyday case that lives
nearest to those rules. Until a real one exists on the terrain, the headroom between benign
behaviour and the guessing threshold is asserted, never measured.

Grounded before deciding. The workstation image already runs a real OpenSSH server that
logs every attempt; a valid login and a fumble-then-login, driven from the users host's
address, produce exactly the lines the telemetry reader already parses:

```
# a clean benign login, from the users host (10.66.2.40), not the attacker (10.66.1.66):
Accepted password for dave from 10.66.2.40 port 51122 ssh2
# the "lost password" case — one failure below the guessing threshold (5), then success:
Failed password for dave from 10.66.2.40 port 51118 ssh2
Accepted password for dave from 10.66.2.40 port 51122 ssh2
```

`parse_sshd` already turns these into `auth_fail`/`auth_ok` events with `src=10.66.2.40`.
Nothing new has to be tailed: the benign signal rides the workstations' own logs, from an
address the metrics already treat as neither attacker nor compromised — so a decision
against it counts as a false positive, with no change to `bench.metrics`.

## Options considered

1. **A legitimate-user emulator as an always-on service (chosen).** Mirror the synthetic
   `users` service on the real terrain: a container on the users host that logs in to real
   workstations with valid accounts read from the run's world, occasionally fumbling once
   first, and browses the real web host. It runs under every defence tier (no profile), so
   whenever a defender is present it has real benign traffic it must not isolate.
   `false_alert_rate` stops being vacuous: it becomes a *proven* zero, and would rise the
   moment a rule overreaches. No new parser, no new metric, no new terrain host beyond the
   one the topology already defines.
2. **Inject benign traffic from the runner, per scenario.** Have `bench.run` exec a benign
   script alongside the attacker each run. It needs no always-on service, but it couples the
   benign load to the runner's timing, duplicates the synthetic model instead of mirroring
   it, and makes "benign traffic was present" a property of the harness rather than of the
   terrain. Rejected: the terrain should carry its own employees, exactly as it carries its
   own attacker.
3. **A dedicated benign-only scenario.** A scenario with no attack, scored only for
   `false_alert_rate`. But `bench.metrics` refuses a run with no ground truth (an attack that
   did not run), and a false rate is only meaningful *during* an intrusion — the question is
   whether the army, while hunting the attacker, also flags the employee beside him.
   Rejected; benign must run concurrently with the attack, which Option 1 gives for free.

## Decision

Option 1. A new emulator `lab/real/benign/benign.py` runs in the existing workstation image
(it already has a real ssh client). Each session it reads the run's world read-only, picks a
real workstation account — never the bait account `admin`, never the decoy host or the
treasure — and logs in over real ssh, running a harmless command; with probability
`USERS_TYPO_RATE` it first presents one wrong password (a single real failure, far below the
guessing threshold of five) and then the right one. It also browses the real web host. It
writes no ground truth and no events: its signal is the workstations' own sshd lines and
nginx's access log, arriving from the users host's address (`10.66.2.40` / `10.66.1.40`),
which is not the attacker's.

`bench.compose` renders the `users` host as a real service (reusing the workstation image,
as the attacker does) and the stale exclusion is removed, so every topology host now has a
real counterpart. The service carries no compose profile, so it is always up — benign
traffic runs under `--defense none` and every higher tier alike. It refuses, like the
attacker toolkit, any target outside the lab network before a packet leaves.

Nothing downstream changes: no new parser role, no new measure, no change to the defender or
the metrics. The real scenarios keep the `false_alert_rate` they already declare; it simply
stops being vacuous.

## Consequences

- **`false_alert_rate` becomes real on the real terrain.** It is now measured against actual
  benign logins happening beside the intrusion. A proven zero means the army hunted the
  attacker without isolating the employee at the next desk; a non-zero would be a real
  overreach the board would now catch. **Connaître** is scored on both halves at last.
- **The guessing rules are exercised at their boundary.** The fumble-then-login case lives
  one step below the `DEFENDER_FAIL_THRESHOLD`; the emulator proves the headroom holds
  instead of asserting it. If a future rule tightens past that boundary, a false alert
  appears immediately.
- **No regression, by construction.** A clean login carries no preceding failures, and a
  single fumble is far below the threshold, so the reference defender raises no alert on
  benign traffic and the real measures are unchanged. The benign user never touches the
  decoy host, the treasure or the bait account, so it springs no tripwire and loots no token.
- **The terrain carries its own employees.** Benign load is a property of the terrain, not
  the harness — the same shape as the synthetic lab, so the two tracks stay comparable.
- **Collateral of eviction is honest, not a false alert.** Under `vanguard`/`sentinel`, when
  the army quarantines a compromised workstation the employee loses access to *that* host
  too — a refused connection, not a defender decision, so it raises no detection and does not
  touch `false_alert_rate`. That is the real cost of containment, shown rather than hidden.
- **Deferred.** A benign database client against the real treasure (to exercise the hunt's
  grace window with real traffic); heavier and more varied benign load (many employees,
  working hours, bursty logins); and calibrating `false_alert_rate`'s `best`/`worst` against
  the veteran and AI-adversary levels like every other threshold. This story adds the first
  real employee; it does not yet crowd the terrain.
