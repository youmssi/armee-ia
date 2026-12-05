### ARM-5 — First contract: the standard report and its signed envelope

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-4 (merged)  ·  **Size:** L

#### Why

Agents, `hq` and the général will exchange reports and orders across three
languages. They need one agreed message and one way to trust it. The design
dossier names the first risk: an attacker who impersonates a unit and tells the
others to stand down. The contract and its signature answer both.

#### Decision

- The report carries what, where, how severe, the reaction the sender already
  took, and the ATT&CK technique when known. Logical host names, never raw
  addresses (ADR-004).
- Messages travel in an `Envelope`: the signed `Inner` (sender, a per-sender
  sequence, the send time, the payload) plus an Ed25519 signature and a key id.
  The signed bytes are the deterministic serialization of `Inner`, carried
  verbatim, so all three languages verify the same bytes.
- `buf` generates the stubs and guards the contract (`buf lint`, `buf breaking`).
  The schema is generated for Python, Go and Rust to prove it compiles for each;
  the signing library and its tests are Python only for now (ADR-004, 2026-12-05).
  Go and Rust gain the library with `hq` and the guard.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `proto/` | — | `armee/v1/report.proto`, `armee/v1/envelope.proto`, buf config |
| `gen/` | — | Python stubs (committed); Go and Rust generated, git-ignored |
| `security/python/` | — | `armee_security`: sign, verify, anti-replay, freshness |
| CI | lint, tests, bench | + a `proto` job: lint, generate, stubs current, no breaking change |

#### Acceptance criteria

- [ ] `buf lint` passes and the contract generates for Python, Go and Rust.
- [ ] A `Report` sealed by a sender round-trips through the envelope and verifies.
- [ ] A tampered payload, a signature from another key, and an unknown sender or
      key id are each refused.
- [ ] A replayed envelope (a sequence that did not advance) is refused.
- [ ] A message outside the freshness window is refused.
- [ ] The committed Python stubs match a fresh `buf generate` (checked in CI).
- [ ] `buf breaking` refuses an incompatible change once the contract is on
      `develop`; the first introduction is allowed.

#### Out of scope

- NATS transport and a publish/subscribe round-trip (arrives with a producer and
  a consumer).
- The Go and Rust signing libraries (with `hq` and the guard).
- Real key enrolment, storage and rotation (the `identity` module of `hq`).
