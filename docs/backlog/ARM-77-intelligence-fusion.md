### ARM-77 — intelligence fusion across intermittent links (epic)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-74 (implant/liaison), ARM-76 (autonomy/capacity measures), ADR-028  ·
**Size:** XL (epic, several stories)  ·
**Theme:** turn partial, scattered observations into one coherent picture

#### Why

A unit in a weak-signal zone gathers only fragments; on reconnection, those fragments must be
**reconstituted** and **reclassified by confidence**, and two units that each hold one half of an
exchange (sender-side / receiver-side) must be **correlated** to recover the whole. The owner wants
to use this to build a global picture an army actually has — never complete in one place.

#### What (epic — later broken into stories)

- **store-and-forward** on the unit: fragments held under intermittent signal, carried until the link
  returns (builds on ARM-76's autonomy/capacity).
- **confidence / quality tagging** at hq: a fragment reconstituted with partial certainty is marked
  as such, not asserted as fact.
- **correlation / fusion**: two units that saw the two halves of one connection are joined into one
  reconstructed exchange. Real substrate — **patrol runs on every host**, so two hosts naturally see
  the two halves of a flow; the fusion is empirical, not simulated.

#### Acceptance

- Red-first: on a real capture, two half-observations from two hosts fuse into one exchange with a
  confidence score; a fragment with no partner stays flagged as partial.
- Grounded: fused from real patrol captures, no fabricated data; visual proof at hq.
- Each story gated green. An ADR for the confidence model (rule-based first; learned is a later
  question).

#### Scope / not yet

- Sequenced last of the four arcs: it fuses over the pivot (ARM-74), the autonomy/capacity measures
  (ARM-76), and the multi-host sensing patrol already provides. Opened only once those land.
