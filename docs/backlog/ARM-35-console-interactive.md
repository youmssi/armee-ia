### ARM-35 — Interactive console panels

**Type:** feature  ·  **Repos:** armee-ia (console)  ·
**Dependencies:** ARM-29/31/32 (competency surfaced)  ·  **Size:** M

#### Why

The competency panels were read-only tables. The map should be explorable: filter the army's
competence by the layer it fights on, and step from a method to the run that proves it.

#### What

The competency component is now a client component ([`Competency.tsx`](../../console/src/components/Competency.tsx)):

- **Layer filter** — a chip row (toutes / db / host / network) narrows the attacker catalogue, the
  defensive postures *and* the per-tier grade columns together, so one click scopes both sides of
  the war to the same layer.
- **Open a training ground** — each catalogue method links to its training ground: the captured
  `reference-<ground>` run on that terrain. The snapshot now carries `trainingGround` per method
  (`bench console-data`), surfaced as a new *Terrain* column.

#### Behaviour

- Clicking `network` leaves the two network methods (T1046, T1090.001), the three network postures
  (Coupe-Feu, Leurre, Épuiser) and the matching grade columns; `toutes` restores the full map.
- Clicking a method's terrain opens `/runs/reference-<ground>` — the proof run for that method.

#### Acceptance

- vitest covers the filter (catalogue + postures narrow, then restore) and the training-ground link.
  Console typecheck / lint / vitest (21) and `next build` green; Python drift guard holds.

#### Next

- Replay an episode on the live map; let the elite (ARM-34) propose from the console.
