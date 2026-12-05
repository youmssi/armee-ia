"""Sign and verify the army's messages (Python).

The envelope's signature is what stops an attacker impersonating a unit and
ordering the others to stand down (ADR-004). This library wraps a payload in a
signed `Envelope` and verifies one on receipt: the signature, the sender's
sequence (anti-replay) and the freshness of the timestamp.

Go and Rust gain the same library with the stories that build `hq` and the guard;
all three must verify each other's signatures, so the signed bytes are the
deterministic serialization of `Inner`, carried verbatim in `Envelope.inner`.
"""

from .signing import (
    FreshnessError,
    ReplayError,
    SequenceGuard,
    SignatureError,
    Signer,
    VerificationError,
    Verifier,
    open_envelope,
    seal,
)

__all__ = [
    "Signer",
    "Verifier",
    "SequenceGuard",
    "seal",
    "open_envelope",
    "VerificationError",
    "SignatureError",
    "ReplayError",
    "FreshnessError",
]
