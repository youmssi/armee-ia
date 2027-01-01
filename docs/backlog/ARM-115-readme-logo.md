### ARM-115 — The README and the handbook show the shù logo

**Type:** chore  ·  **Repos:** shu  ·
**Dependencies:** ARM-108 — merged  ·  **Size:** S

#### Why

The README header and the handbook still showed the former emblem (a shield holding a hierarchy
of units). The owner asked on 1 January 2027 why the shù logo was not there.

#### Decision

`docs/assets/logo.svg` becomes the shù logo, the same drawing as the product site: the spider
(ngam) inside the lozenge (ndop), ink and red. In a dark theme the ink turns to the site's paper
colour so the logo stays visible. The README and the handbook (logo and favicon) already read
this file; the README's alternative text describes the new drawing.

#### Acceptance criteria

- [x] The README header and the handbook show the spider-in-lozenge logo.
- [x] `mkdocs build --strict` passes.
