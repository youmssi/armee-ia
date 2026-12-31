### ARM-93 — a reconstituted fragment is tagged by confidence (Arc D, step 1)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-91 (the cut-off implant), ARM-92 (store-and-carry), ADR-028, ADR-032  ·
**Size:** S  ·  **Theme:** the first step of intelligence fusion — hold a late fragment as partial

#### Why

Arc D (ARM-77) turns scattered partial observations into one picture. The owner chose to start
with the confidence tag: a fragment carried in from a blackout must be marked as reconstituted,
not asserted as fact, so the picture an army acts on never reads a late, uncorroborated fragment
as firm. The confidence model is rule-based first (ADR-032), the open question ADR-028 left.

#### What

- **ADR-032** — the rule-based confidence model: *confirmed* (observed live) vs *partial*
  (gathered during a blackout and carried in on reconnection). Correlating two units raises a
  partial later (ARM-77's next story); this does not build it.
- **bench/fusion.py** — the pure reduction: `tag_fragments` tags each observation that reached hq,
  and `reconstitute` reports hq's picture — confirmed against partial, and the share of records
  that are only reconstituted. A blackout fragment never carried out is lost, not in the picture.
- **bench fusion** — renders the picture, the way `bench autonomy` and `bench capacity` do; the
  same `RR7-autonomy` capture feeds all three. Surfacing it inside the Go hq is a follow-up.

#### Behaviour (the committed real capture, vanguard, seed 1)

hq saw cycles 1–3 and 8 live (confirmed) and received the four blackout cycles late on
reconnection (partial). `bench fusion` → `4 fragments confirmés, 4 partiels (84 enregistrements
reconstitués) — part partielle 0,50`: half of hq's picture is reconstituted, held as partial.

#### Acceptance

- [x] Red-first: a live fragment is confirmed, a carried one partial, a never-carried one lost;
  the picture counts firm against reconstituted (`tests/test_fusion.py`).
- [x] Grounded: the measure recomputed from the committed real capture marks the blackout haul
  partial.
- [x] `ruff check` + `ruff format --check` + `pytest` clean.

#### Scope / not yet

- **Correlation / fusion**: two units that each saw one half of a flow joined into one exchange,
  raising a partial to confirmed — the next Arc D story (ARM-77), on real patrol captures.
- A **learned** confidence model stays a later question (ADR-028, ADR-032).
- Surfacing the picture on the console / hq — a follow-up, as the measures were.
