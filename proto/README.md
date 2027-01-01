# Contracts

The Protobuf messages the army shares (ADR-004). One definition here, generated
for every language, so Rust agents, the Go `hq` and the Python général speak the
same words.

## Rules

- **Additive only.** A published field is never renumbered, retyped or reused.
  Retire one with `reserved`. `buf breaking` enforces this in CI against `develop`.
- **No secrets, no raw topology** in a message. Locations are logical names; the
  fleet resolves them.
- Generated code is never edited by hand; regenerate with `buf generate`.

## Messages

- `shu/v1/report.proto` — the standard report: what, where, severity, the
  reaction the sender already took, the ATT&CK technique when known.
- `shu/v1/envelope.proto` — the signed envelope. `Inner` (sender, sequence,
  time, payload) is serialized and signed with Ed25519; `Envelope` carries those
  bytes, the signature and the key id.

- `armee/v1/` — the same two messages under the product's former name, frozen and
  deprecated since ARM-110. No code uses them; they stay so no published contract
  breaks, and go only with a story that accepts that break.

## Generating

From the repository root:

```bash
buf lint proto
buf generate proto          # writes language stubs (see buf.gen.yaml)
buf breaking proto --against '.git#branch=develop,subdir=proto'
```

Python stubs land in `gen/python/`; Go and Rust outputs are declared for the
stories that build those units. The signing library that uses these messages is
in `security/` (Python today; Go and Rust join with `hq` and the guard).
