### ARM-106 — a handbook site a team can open: the docs/ folder rendered with navigation, search and a light/dark theme

**Type:** chore  ·  **Repos:** armee-ia  ·  **Dependencies:** none  ·  **Size:** S  ·
**Theme:** a team that takes over the army can install, run and test it without asking

#### Why

The way into `armee-ia` is spread over the README, `AGENTS.md`, `.env.example`, each unit's
README and the `--help` of the bench's subcommands. A team taking the project over has no
single place to start, no search, and nothing that checks those pages still hold together.

#### Decision

MkDocs Material in this repository, rendering `docs/` ([ADR-035](../adr/035-team-handbook-site.md),
which amends ADR-007 for the team handbook only). This story lays the site down; the install,
environment, CLI and API pages follow in ARM-107 and ARM-108.

#### Behaviour

| Where | Before | After |
|---|---|---|
| repository root | no site | `mkdocs.yml`: navigation over `docs/`, search, light/dark toggle |
| `docs/index.md` | — | the handbook's home: what the army is, where to start, what each section holds |
| `pyproject.toml` | — | a `docs` extra with pinned MkDocs and Material for MkDocs |
| CI | — | a `docs` job runs `mkdocs build --strict` |

#### Acceptance criteria

- [ ] `pip install -e ".[docs]"` then `mkdocs serve` serves the site locally.
- [ ] `mkdocs build --strict` passes, in CI and locally; `site/` is ignored by git.
- [ ] The navigation reaches the home page, the engineering guides, the ADRs, the backlog,
      the vision notes and the handoff document.
- [ ] The theme offers light and dark, and the search finds a word from any page.
- [ ] Links from existing pages to files outside `docs/` do not fail the build.

#### Out of scope

- The install, environment, CLI and API pages (ARM-107, ARM-108).
- Publishing the site on the web: a decision of the owner.
- The customer site and the Scalar API reference of ADR-007.
