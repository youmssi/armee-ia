### ARM-95 — the fusion payoff: a confirmed flow raises a partial fragment (Arc D, step 3)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-93 (confidence tagging), ARM-94 (flow correlation), ADR-032, ADR-033  ·
**Size:** S  ·  **Theme:** join the two halves of fusion into one coherent picture

#### Why

ARM-93 held a fragment an implant carried in from a blackout as *partial*; ARM-94 correlated two
patrols' legs of an in-lab flow into a *confirmed* exchange. The owner chose to join them: when a
flow seen from both ends corroborates that the implant's host was really on the wire, hq raises
that host's partial fragments to confirmed. Two independent observations become one firm picture —
the aim of Arc D (ADR-028).

#### What

- **bench/fusion.py** — `fuse(journal, flow_events, host)`: tag the fragments (ARM-93), correlate
  the flows (ARM-94), and when a confirmed exchange names the implant's host, lift that host's
  partial fragments to confirmed. Pure. `bench fuse` renders the fused picture.
- Grounded on the two real captures already committed: the implant journal (its blackout haul,
  ARM-92/93) and the two-patrol flow capture (ARM-94), both for ws2.

#### Behaviour (the committed real captures, host ws2)

The implant carried 4 fragments (84 records) in from its blackout, held partial. The real flow
capture confirms a ws2 exchange seen from both ends. `bench fuse` →
`4 fragments partiels de ws2 relevés par 1 flux confirmé(s) (84 enregistrements) — image ferme`:
the partial fragments are raised, and hq's picture of ws2 is firm.

#### Acceptance

- [x] Red-first: a confirmed flow from the host raises its partial fragments; a half (one patrol)
  or a flow for another host does not (`tests/test_fusion_fuse.py`).
- [x] Grounded: the two committed real captures fuse into a firm picture.
- [x] `ruff check` + `ruff format --check` + `pytest` clean.

#### Scope / not yet

- **A time window:** the quarantine severs the implant's flows during the blackout, so the
  corroborating flow is from before the cut or after the release; a per-window match (rather than
  per-host over the run) is a later refinement.
- Surfacing the fused picture on the console / hq — a follow-up, as the measures were.
- A single capture that carries both the journal and the flows from one run — a convenience
  follow-up; the two real captures are of the same host.
