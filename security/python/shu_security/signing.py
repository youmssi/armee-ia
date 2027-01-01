"""Ed25519 signing and verification of the army's envelopes."""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from google.protobuf import any_pb2
from google.protobuf.message import Message
from google.protobuf.timestamp_pb2 import Timestamp

from armee.v1 import envelope_pb2

# A received message older than this is rejected: a captured envelope cannot be
# replayed indefinitely. Generous enough for clock skew between sites.
DEFAULT_MAX_AGE_S = 300.0


class VerificationError(Exception):
    """Base class: any reason an envelope is not trustworthy."""


class SignatureError(VerificationError):
    """The signature does not match the bytes or the sender's key."""


class ReplayError(VerificationError):
    """The sequence number did not advance: a replayed or reordered message."""


class FreshnessError(VerificationError):
    """The timestamp is outside the accepted window."""


def _inner_bytes(sender_id: str, sequence: int, sent_at: float, payload: Message) -> bytes:
    """The exact bytes that are signed: a deterministically serialized Inner.

    `deterministic=True` makes map fields and the rest stable across languages and
    runs, so Go and Rust produce the identical bytes for the identical message.
    """
    any_payload = any_pb2.Any()
    any_payload.Pack(payload)
    timestamp = Timestamp()
    timestamp.FromNanoseconds(int(sent_at * 1_000_000_000))
    inner = envelope_pb2.Inner(
        sender_id=sender_id, sequence=sequence, sent_at=timestamp, payload=any_payload
    )
    return inner.SerializeToString(deterministic=True)


@dataclass
class Signer:
    """One sender's identity: its private key, its id, and its message counter."""

    sender_id: str
    key_id: str
    _private_key: Ed25519PrivateKey
    _sequence: int = 0

    @classmethod
    def generate(cls, sender_id: str, key_id: str = "k1") -> Signer:
        return cls(sender_id, key_id, Ed25519PrivateKey.generate())

    def public_key_bytes(self) -> bytes:
        from cryptography.hazmat.primitives import serialization

        return self._private_key.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw
        )

    def seal(self, payload: Message, now: float | None = None) -> envelope_pb2.Envelope:
        """Wrap `payload` in a signed envelope, advancing this sender's sequence."""
        self._sequence += 1
        sent_at = time.time() if now is None else now
        inner = _inner_bytes(self.sender_id, self._sequence, sent_at, payload)
        signature = self._private_key.sign(inner)
        return envelope_pb2.Envelope(inner=inner, signature=signature, key_id=self.key_id)


@dataclass
class SequenceGuard:
    """Remembers the last sequence accepted per sender, to refuse replays."""

    _last: dict[str, int] = field(default_factory=dict)

    def check_and_store(self, sender_id: str, sequence: int) -> None:
        if sequence <= self._last.get(sender_id, 0):
            raise ReplayError(
                f"sequence {sequence} for {sender_id!r} is not after {self._last.get(sender_id, 0)}"
            )
        self._last[sender_id] = sequence


class Verifier:
    """Checks envelopes against the public keys of enrolled senders."""

    def __init__(self, max_age_s: float = DEFAULT_MAX_AGE_S):
        self._keys: dict[tuple[str, str], Ed25519PublicKey] = {}
        self._max_age_s = max_age_s
        self._sequences = SequenceGuard()

    def enroll(self, sender_id: str, key_id: str, public_key_bytes: bytes) -> None:
        self._keys[(sender_id, key_id)] = Ed25519PublicKey.from_public_bytes(public_key_bytes)

    def open(self, envelope: envelope_pb2.Envelope, now: float | None = None) -> any_pb2.Any:
        """Verify an envelope and return its payload, or raise VerificationError."""
        inner = envelope_pb2.Inner()
        try:
            inner.ParseFromString(envelope.inner)
        except Exception as exc:  # noqa: BLE001 — any parse failure is untrustworthy
            raise VerificationError(f"inner does not parse: {exc}") from exc

        key = self._keys.get((inner.sender_id, envelope.key_id))
        if key is None:
            raise SignatureError(
                f"no enrolled key {envelope.key_id!r} for sender {inner.sender_id!r}"
            )
        try:
            key.verify(envelope.signature, envelope.inner)
        except InvalidSignature as exc:
            raise SignatureError("signature does not match") from exc

        moment = time.time() if now is None else now
        age = moment - inner.sent_at.ToNanoseconds() / 1_000_000_000
        if abs(age) > self._max_age_s:
            raise FreshnessError(f"message age {age:.1f}s outside ±{self._max_age_s}s")

        self._sequences.check_and_store(inner.sender_id, inner.sequence)
        return inner.payload


def seal(signer: Signer, payload: Message, now: float | None = None) -> envelope_pb2.Envelope:
    return signer.seal(payload, now=now)


def open_envelope(
    verifier: Verifier, envelope: envelope_pb2.Envelope, now: float | None = None
) -> any_pb2.Any:
    return verifier.open(envelope, now=now)
