### ARM-83 — the général's real buttons: approve/reject wired to hq (Arc B, end-to-end)

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-81 (the desk), ARM-82 (the hq backend), ADR-029, ADR-025  ·  **Size:** S

#### Why

ARM-81 rendered the gate; ARM-82 gave hq the decision backend. This story closes the loop: the
général **clicks** Approuver / Rejeter in the console and the decision goes to hq — the human
genuinely on the loop (vision §1, "voir son système", now also act on it).

#### What

- **`console/src/lib/live.ts`** — `useHqCommand` (poll `GET /v1/command`, same pattern as
  `useHqFleet`), plus `defaultCommandFetcher` and `defaultDecisionPoster` (`POST .../approve|reject`).
- **`console/src/components/ApprovalDesk.tsx`** — now a client component. When `hqUrl`
  (`NEXT_PUBLIC_HQ_URL`) is set and hq answers, it reads the **live** board and shows
  Approuver/Rejeter on each escalated, still-pending proposal; a click posts the decision to hq as
  `general-console` (a human label — hq refuses any machine id) and the board refreshes at once.
  With no hq it falls back to the snapshot the bench writes, read-only (unchanged behaviour).
- **`console/src/app/page.tsx`** passes `hqUrl`; CSS for the buttons / live badge.

#### Acceptance

- Red-first (`ApprovalDesk.test.tsx`): no buttons when hq is absent; with an injected live board +
  poster, clicking Approuver sends `(hqUrl, id, "approve", "general-console")` to hq.
- Console gates: `npm run lint`, `npm test` (vitest 53), `npm run build` — all clean.
- **End-to-end visual proof**: hq seeded with the real snapshot board; the console, pointed at hq,
  shows "relié à hq" and the buttons; clicking Approuver on the maneuver and Rejeter on the doctrine
  moves them to "approuvé (general-console)" / "rejeté" and drops "en attente du général" 2 → 0 — and
  hq's own state confirms `c2 approved` / `c4 rejected` by `general-console`.

#### Scope / not yet

- A single console approver label (`general-console`); real per-user auth is out of scope.
- Seeding hq's board from the bench and the per-decision after-action report are follow-ups.
