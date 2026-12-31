# ADR-032: a reconstituted fragment is tagged by confidence, rule-based first

- **Status:** accepted
- **Date:** 2026-12-31
- **Story:** ARM-93 (Arc D, step 1)

## Context

Arc D (ADR-028, ARM-77) turns scattered partial observations into one picture. An implant cut off
from command stores what it gathers and carries it out when the link returns (ARM-91, ARM-92). hq
then holds two kinds of observation: those it saw live, and those carried in late from a blackout.
A fragment reconstituted from a blackout must be marked as such — held with partial certainty, not
asserted as fact — so the picture an army acts on never reads a late, uncorroborated fragment as
firm. ADR-028 left open whether the confidence model is rule-based or learned.

## Options considered

1. **Assert every carried fragment as fact.** Cons: a fragment gathered while cut off was never
   corroborated live; treating it as firm is exactly the error fusion must avoid.
2. **A rule-based confidence tag** — a fragment is *confirmed* when hq observed it live, *partial*
   when it was gathered during a blackout and carried in afterwards. A later correlation with a
   partner observation (the next Arc D story) can raise a partial to confirmed. Pros: grounded in
   what the journal already records (`offline`, `carry`); pure and testable; legible. Cons: coarse
   (two levels) until correlation adds a third path.
3. **A learned confidence model.** The eventual aim, but it needs labelled fusion outcomes that do
   not exist yet, and it is not legible. Premature.

## Decision

Option 2, rule-based, two levels for this first slice.

- **confirmed (1.0):** the fragment was observed while the implant was in contact — hq saw it live.
- **partial (0.5):** the fragment was gathered during a blackout and carried in on reconnection. It
  is marked reconstituted, not fact.
- A fragment gathered during a blackout but never carried out (the implant was stopped first) never
  reaches hq, so it is not a fragment in the picture.
- **Correlation raises confidence, later.** Two units that each hold one half of an exchange confirm
  a partial fragment (ARM-77's next story). This ADR leaves that path open and does not build it.

The tagging is a pure reduction of the implant journal (`bench/fusion.py`), surfaced by
`bench fusion`, as autonomy and capacity are; surfacing it inside the Go hq is a follow-up.

## Consequences

- hq's reconstituted picture distinguishes what it saw live from what it pieced together late, and
  never asserts a blackout fragment as firm.
- The model is coarse (two levels) until correlation lands; that is deliberate for a first slice.
- Learned confidence stays a later question, as ADR-028 framed it.
