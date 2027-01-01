### ARM-113 — The site is shu.mrvin100.de

**Type:** chore  ·  **Repos:** shu  ·
**Dependencies:** ARM-110 — merged  ·  **Size:** S

#### Why

ARM-110 named the product site `shù.mrvin100.de` (`xn--sh-pka.mrvin100.de`). The owner set the
live domain to `shu.mrvin100.de`, without the accent, on 1 January 2027.

#### Decision

Every link to the product site (README, handbook, package metadata, hand-off document) points to
`https://shu.mrvin100.de`. The product name stays shù in text.

#### Acceptance criteria

- [x] No file outside the ARM-110 story names `xn--sh-pka` or `shù.mrvin100.de`.
- [x] `mkdocs build --strict` and the tests pass.
