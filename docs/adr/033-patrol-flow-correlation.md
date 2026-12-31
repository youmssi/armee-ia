# ADR-033: the patrol senses in-lab flows from both ends, and hq correlates them

- **Status:** accepted
- **Date:** 2026-12-31
- **Story:** ARM-94 (Arc D, step 2)

## Context

ADR-032 (ARM-93) began fusion by tagging a late fragment as partial until a partner confirms it.
The confirming partner is the other end of the same observation. ADR-028 named the real substrate:
the patrol runs on every workstation, so two hosts naturally see the two halves of a connection
between them. But the patrol (ADR-014) only reported a *call home* — an outbound connection to an
off-map destination — so an in-lab flow between two lab machines was seen by neither report.

## Options considered

1. **A new sensor for in-lab flows.** Cons: a second agent to build, deploy and reason about, when
   the patrol already reads the per-namespace socket table every tick.
2. **Extend the patrol** to report an in-lab flow as well as a call home. A connection whose remote
   is an assigned lab address (on the map) is one leg of a conversation between two machines; the
   patrol reports it with both endpoints. The two patrols, one on each host, each report their leg;
   hq joins the two reports that share the same endpoint pair into one exchange. Pros: reuses the
   patrol's existing read and dedup; grounded in real sockets; the pure parse and classification are
   unit-tested. Cons: more lines on the wire (every in-lab connection, not just calls home).
3. **Correlate at the packet layer (pcap).** More faithful, but heavy and not needed: the socket
   table already names both endpoints of each leg.

## Decision

Option 2.

- **The patrol reports an in-lab flow.** A connection whose remote address is in the baseline (on
  the map) and not loopback is a flow; the patrol prints `flow host=<h> local=<ip:port>
  remote=<ip:port>`, deduplicated by the connection's endpoints, beside the `beacon` line it already
  prints for calls home. Off-map remotes stay beacons; the two are disjoint.
- **hq correlates by the endpoint pair.** Each leg carries both endpoints; the sender sees
  `local=A remote=B`, the receiver `local=B remote=A`. The unordered pair `{A, B}` is the same, so a
  flow reported by two hosts is one exchange corroborated from both ends — **confirmed**. A flow only
  one patrol saw is a **half**: its partner has yet to confirm it (the far host runs no patrol, or
  the leg was missed). This is the confirming partner ADR-032 left open.
- **Rule-based, as ADR-032.** Two levels; a learned model stays a later question.

## Consequences

- hq can tell a flow it saw from both ends from one it saw from only one, the first correlation of
  Arc D's fusion, grounded on real patrol captures (`captures/real-sentinel-flow.jsonl`).
- The patrol reports every in-lab connection, which is noisier than calls home alone; hq's
  correlation collapses the two legs of each into one exchange.
- Raising a *partial carried fragment* (ADR-032) to confirmed by a correlated partner — realised in
  ARM-95 (`bench fuse`), which uses this flow correlation.
