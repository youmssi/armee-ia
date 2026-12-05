### ARM-6 — Decoys: fake accounts, files and services

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-2 (merged)  ·  **Size:** M

#### Why

Threshold rules stop the recruit and miss the veteran: the v1 baseline detects
the quiet-recon veteran 0 times out of 30. A veteran is quiet precisely because
it stays under every counter. Deception answers a different question — not "how
much?" but "should this have been touched at all?". A decoy is bait no
legitimate user ever reaches, so a single contact is a near-certain intruder.
This is the doctrine's *« Toute guerre repose sur la tromperie »* made
measurable, and the first of the "peasant soldiers" the architecture names.

#### Decision

- Decoys are part of the terrain, driven by the topology and the run's world,
  not hardcoded. Three kinds, as the doctrine and `ARCHITECTURE.md` name them:
  a **decoy service** (a whole bait host that looks like a file server),
  **decoy accounts** (bait usernames on the real workstations) and **decoy
  files** whose fake token is a **honeytoken** the treasure recognises.
- A decoy is indistinguishable from the real thing to the attacker: a bait login
  answers `FAIL` like any bad password, a honeytoken answers `DENIED` like any
  bad token. The only visible effect is on the defender's side.
- The reference defender isolates a source on its **first** decoy contact — no
  window, no threshold — because a decoy has no legitimate traffic to average
  against. The attacker scripts are unchanged: the veteran trips a decoy by doing
  exactly what it already did.
- The phase-1 principle `tromperie` gains its first measure, `deception_detected`
  (a decoy produced a true-positive isolation), scored by the scanning and
  guessing scenarios where a decoy is guaranteed to be touched.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `topology.json` | web, ws1, ws2, db, users, attacker | + `backup`, role `decoy`, office zone |
| `lab/services/` | web, workstation, db, users | + `decoy.py`: any contact → `decoy_contact` |
| workstation / db | real users, files, token | also know bait users, bait files, honeytokens |
| reference defender | probe / fail / bad-token rules | + isolate on first `decoy_contact` |
| doctrine | `tromperie` unmeasured (phase 1) | measured by `deception_detected` |
| bench | V1 veteran detected 0/30 | V1 tripped by the decoy host |

#### Acceptance criteria

- [ ] A decoy host, bait accounts, bait files and honeytokens come from the
      topology and the world; no address or secret is hardcoded in a service.
- [ ] Any connection to the decoy host, a login with a bait account, a read of a
      bait file, or a honeytoken at the treasure each emit a `decoy_contact`.
- [ ] A bait login returns `FAIL` and a honeytoken returns `DENIED`: a decoy is
      indistinguishable from a real failure to the attacker.
- [ ] Legitimate users never touch a decoy, so a decoy never raises a false alert.
- [ ] The reference defender isolates the source on the first decoy contact; for
      a honeytoken relayed through a foothold it isolates that foothold.
- [ ] `deception_detected` is produced by the metrics and scores the `tromperie`
      principle; the doctrine still has nineteen principles.
- [ ] The committed compose file and the attacker's target set include the decoy.
- [ ] Tests cover each criterion above.

#### Out of scope

- Adaptive or generated decoys, and decoys that page the général (later phases).
- Decoys as standalone network appliances outside a host (patrol, Phase 3).
- Catching the stolen-credentials veteran (V2), which walks straight to a known
  real file; that gap is for the guard and the général, not deception alone.
