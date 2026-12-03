# ADR-004: Protobuf contracts and signed messages over NATS

- **Status:** accepted
- **Date:** 2026-12-03
- **Story:** ARM-1

## Context

Rust, Go and Python exchange reports and orders. The design dossier names the
number one risk: an attacker who impersonates the général and orders every agent
to stand down.

## Options considered

1. **Free-form JSON.** Cons: no checkable contract; drift between languages.
2. **mTLS only.** Cons: a compromised colonel could relay forged orders.
3. **Protobuf contracts and signed envelopes over NATS with mTLS.**

## Decision

Option 3.

- Each message is defined once in `proto/` and generated for each language with
  `buf`; `buf breaking` in CI refuses unannounced incompatible changes.
- Every message travels in an envelope: sender id, timestamp, sequence number
  (anti-replay), payload, Ed25519 signature over all of it.
- Transport is NATS (JetStream where a message must survive an outage) with mTLS.
  A colonel relays but cannot forge a général's order; grave orders also carry a
  human approval signature when the doctrine requires it.
- Agent keys are issued at enrolment (`identity`) and can be revoked.
- The REST API for clients is separate and described by OpenAPI (ADR-001).

## Consequences

- The first contract (Phase 1) is the standard report: what, where, severity,
  action already taken.
- The doctrine test for "La Voie" (a forged order signed with a stolen key)
  becomes measurable as soon as this contract exists.
