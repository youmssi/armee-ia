### ARM-104 — fusion weighs its sources: a fragment needs independent corroboration, contradictions are kept, one planted feed cannot firm the picture

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-93 (confidence tagging), ARM-94 (flow correlation), ARM-95 (fusion
payoff), ARM-96 (console fusion), ADR-032, ADR-033 — merged  ·
**Size:** M  ·  **Theme:** a firm picture rests on independent observations that agree

#### Why

Today's fusion raises too easily, in three ways the code shows:

- **Any confirmed flow raises everything.** `fuse()` lifts *all* of a host's partial fragments as
  soon as one confirmed exchange names the host, whatever the flow and whenever it happened. The
  flow proves the host was on the wire at some point; it says nothing about what the fragments
  claim.
- **Two legs are trusted on their word.** `correlate()` counts an exchange as confirmed when two
  `flow` events carry two different `host` values. The host is read from the event body, so one
  feed that writes both legs under two names fabricates a confirmation.
- **Disagreement is invisible.** There is no state for "one source says yes, another says no". A
  fragment contradicted by a live observation (the guard shows the host quarantined at the time
  the fragment claims a connection) still rises.

A général deciding on that picture (ADR-034 reads `intel_confidence` from it) can be moved by a
single planted feed.

#### Decision

Rule-based, legible, in the line of ADR-032 and ADR-033:

- **Every observation carries its source, set by the reader, not by the event.** The source is
  the unit and its sensor kind (`patrol@ws1`, `guard@ws2`, `implant@ws2`, `defender`), taken from
  the stream or capture file the observation came from. A `host` field inside the body is data to
  check, never the source. When orders and reports travel signed (ADR-004), the signature names
  the source; until then the bench's reader does.
- **Corroboration needs independence.** A partial fragment rises only on observations from at
  least **two independent sources other than the one that carried it in**, where independent
  means a different unit on a different host, or a different sensor kind. Two legs of a flow from
  the same source count as one.
- **Weights by sensor kind, combined without letting one source dominate.** Each kind has a weight
  in 0..1 in one config file; a fragment's corroboration score combines the best observation of
  each independent source (one per source, so volume buys nothing). Bands from the score:
  `confirmed`, `partial`. A single source can never reach `confirmed`, whatever it emits.
- **Corroboration must match the claim.** An observation supports a fragment only if it concerns
  the same host and overlaps the fragment's time window (the per-window match ARM-95 left for
  later). A flow before the cut does not confirm what was gathered during it.
- **Contradiction is a state.** When an independent source asserts the opposite within the same
  window (a guard event showing the host isolated, a patrol on the far end reporting no such
  flow while it was running), the fragment becomes `disputed`: shown to the général with both
  sides, never firm, and `intel_confidence` reads it as not firm (ADR-034).
- **The two-level legacy view is kept** for the console until it learns the third state:
  `disputed` maps to partial there.
- The story records the model as ADR-036 (amends ADR-032 and ADR-033).

#### Behaviour

| Where | Before | After |
|---|---|---|
| `bench fuse`, committed ws2 captures | 4 fragments raised by 1 confirmed flow | raised only if two independent sources overlap the fragments' window; otherwise they stay partial, and the line says which source was missing |
| a feed writing both legs of a flow under two host names | confirmed exchange | one source: `half`, never confirmed |
| a fragment whose window the guard shows quarantined | rises | `disputed`, both sides listed |
| hq fused picture / console | firm or partial | firm, partial or disputed (console shows disputed as partial with a note until it learns the state) |
| `intel_confidence` (ARM-99) | firm on any confirmed | firm only on confirmed; disputed is not firm |

#### Acceptance criteria (each written as a failing test first)

- [ ] **Source from the reader** (`tests/test_fusion_sources.py`): the same events read from two
  files are two sources; the same events with two `host` values read from one file are one source.
- [ ] **Planted feed**: one source emitting both legs of a flow, many times, never produces a
  confirmed exchange and never raises a fragment.
- [ ] **Independence**: two observations from the same unit, or from two units of the same kind
  on the same host, count once; a patrol on another host plus a guard event count as two.
- [ ] **No self-corroboration**: the implant that carried a fragment cannot corroborate it.
- [ ] **Window match**: a confirmed flow wholly before the blackout does not raise a fragment
  gathered during it; one overlapping the fragment's window does (with a second source).
- [ ] **Contradiction**: an independent observation that asserts the opposite in the window makes
  the fragment `disputed`; adding more agreeing observations from the *same* source does not undo
  it; a second independent source that agrees is shown beside the disagreement, not over it.
- [ ] **Weights in one place**: changing a sensor kind's weight in the config file changes the
  score; a test fails if a weight is written anywhere else.
- [ ] **Volume buys nothing**: 1 or 1,000 agreeing observations from one source give the same
  score.
- [ ] **Committed captures re-read honestly**: the ws2 captures are re-scored and the result is
  reported as it comes out. If they no longer firm the picture, the report says which source is
  missing; the old "image ferme" line is not kept by adjusting the rule.
- [ ] **Legacy two-level view**: `disputed` maps to partial for the console snapshot, and the
  console's drift test still passes after `python -m bench console-data`.
- [ ] `ruff format --check`, `ruff check`, `pytest` clean; console `npm run test` and `npm run build`
  clean if the snapshot changes.

#### Tasks (in order, each red then green)

1. Write the planted-feed and source-from-reader tests against today's `correlate()`; watch them
   fail. Then give every observation a `source` set by the readers in `bench/fusion.py` and
   correlate by distinct sources.
2. Test independence, self-corroboration and volume. Then add the source weights file and the
   per-source combination.
3. Test the window match. Then add fragment windows (from the journal's cycles and timestamps)
   and match observations to them; this needs the patrol's flow events to carry a timestamp, which
   the reader already stamps on arrival if the patrol does not.
4. Test contradiction and the `disputed` state. Then read guard enforcement and patrol coverage
   as possible contradictions.
5. Map `disputed` to the legacy two-level view; regenerate the console snapshot; keep the drift
   test green.
6. Write ADR-036 (amends ADR-032 and ADR-033).
7. Re-score the committed captures; report the result as it is; record the story.

#### Out of scope

- Signed sources (ADR-004): the reader stands in for the signature until reports travel signed.
- A learned confidence model (still ADR-032's later question).
- Showing `disputed` as its own state on the console: a follow-up once the bench produces it.
- Hunting for which source was planted: this story makes one source unable to firm the picture;
  attributing a bad feed is a later concern.
