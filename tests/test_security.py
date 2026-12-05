"""The Ed25519 signing library: a signed report round-trips, and every forgery
or replay is refused. This is the test for the army's number-one risk.
"""

import pytest

from armee.v1 import report_pb2
from armee_security import (
    FreshnessError,
    ReplayError,
    SignatureError,
    Signer,
    VerificationError,
    Verifier,
)


def a_report(summary="port scan from the office"):
    return report_pb2.Report(
        report_id="r1",
        sender_id="guard-ws2",
        severity=report_pb2.SEVERITY_SERIOUS,
        rule="port_scan",
        summary=summary,
        reaction=report_pb2.REACTION_ISOLATED_HOST,
        attack_technique="T1046",
        location=report_pb2.Location(host="ws2", zone="office", source="10.66.2.66"),
        details={"ports": "21,23,445"},
    )


def enrolled():
    signer = Signer.generate("guard-ws2", key_id="k1")
    verifier = Verifier()
    verifier.enroll(signer.sender_id, "k1", signer.public_key_bytes())
    return signer, verifier


def test_a_signed_report_round_trips():
    signer, verifier = enrolled()
    envelope = signer.seal(a_report(), now=1000.0)
    payload = verifier.open(envelope, now=1000.5)
    out = report_pb2.Report()
    assert payload.Unpack(out)
    assert out.summary == "port scan from the office"
    assert out.attack_technique == "T1046"
    assert out.details["ports"] == "21,23,445"


def test_a_tampered_payload_is_refused():
    signer, verifier = enrolled()
    envelope = signer.seal(a_report(), now=1000.0)
    envelope.inner = envelope.inner[:-1] + bytes([envelope.inner[-1] ^ 0x01])
    with pytest.raises(SignatureError):
        verifier.open(envelope, now=1000.0)


def test_a_signature_from_another_key_is_refused():
    signer, verifier = enrolled()
    impostor = Signer.generate("guard-ws2", key_id="k1")  # same ids, different key
    envelope = impostor.seal(a_report(), now=1000.0)
    with pytest.raises(SignatureError):
        verifier.open(envelope, now=1000.0)


def test_an_unknown_sender_or_key_is_refused():
    signer, verifier = enrolled()
    stranger = Signer.generate("colonel-office", key_id="k9")
    with pytest.raises(SignatureError, match="no enrolled key"):
        verifier.open(stranger.seal(a_report(), now=1000.0), now=1000.0)


def test_a_replayed_envelope_is_refused():
    signer, verifier = enrolled()
    first = signer.seal(a_report(), now=1000.0)
    second = signer.seal(a_report(), now=1001.0)
    verifier.open(first, now=1000.0)
    verifier.open(second, now=1001.0)
    with pytest.raises(ReplayError):
        verifier.open(first, now=1001.0)  # replay of the first
    with pytest.raises(ReplayError):
        verifier.open(second, now=1001.0)  # same sequence again


def test_a_stale_message_is_refused():
    signer, verifier = enrolled()
    envelope = signer.seal(a_report(), now=1000.0)
    with pytest.raises(FreshnessError):
        verifier.open(envelope, now=1000.0 + 10_000)


def test_the_sequence_strictly_increases():
    signer = Signer.generate("guard-ws2")
    one = signer.seal(a_report(), now=1.0)
    two = signer.seal(a_report(), now=2.0)
    from armee.v1 import envelope_pb2

    a, b = envelope_pb2.Inner(), envelope_pb2.Inner()
    a.ParseFromString(one.inner)
    b.ParseFromString(two.inner)
    assert (a.sequence, b.sequence) == (1, 2)


def test_every_specific_error_is_a_verification_error():
    assert issubclass(SignatureError, VerificationError)
    assert issubclass(ReplayError, VerificationError)
    assert issubclass(FreshnessError, VerificationError)
