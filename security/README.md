# Signing

The army's messages travel in a signed envelope (ADR-004). The signature is what
stops an attacker impersonating a unit and ordering the others to stand down, so
every receiver verifies it before acting.

## What is signed

`Inner` (sender id, a per-sender sequence number, the send time, and the payload)
is serialized **deterministically** and signed with Ed25519. The `Envelope`
carries those exact bytes, the signature and the key id. A receiver re-parses the
bytes it was given, checks the sender's key, the sequence (anti-replay) and the
freshness window, then hands back the payload.

Deterministic serialization is what lets Rust, Go and Python verify one another:
the same message always produces the same signed bytes.

## Python

`armee_security` (in `security/python/`) is the first implementation, used by the
Python général and the bench. Go and Rust gain the same library with the stories
that build `hq` and the guard; all three must verify each other's envelopes, which
the cross-language signing tests will check once two languages exist.

```python
from armee.v1 import report_pb2
from armee_security import Signer, Verifier

signer = Signer.generate("guard-ws2")
verifier = Verifier()
verifier.enroll(signer.sender_id, "k1", signer.public_key_bytes())

envelope = signer.seal(report_pb2.Report(summary="port scan", attack_technique="T1046"))
payload = verifier.open(envelope)  # raises on a bad signature, replay or stale message
```

Keys here are generated in memory for tests and the lab. Real enrolment, storage
and rotation of agent keys belong to the `identity` module of `hq`.
