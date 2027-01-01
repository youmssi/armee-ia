### ARM-106 — a handbook a team can follow: install, configure, test, and the CLI and API reference, in a site built from docs/

**Type:** chore  ·  **Repos:** armee-ia  ·  **Dependencies:** none  ·  **Size:** M  ·
**Theme:** a team that takes over the army can install, run and test it without asking

#### Why

The way into `armee-ia` is spread over the README, `AGENTS.md`, `.env.example`, each unit's
README and the `--help` of the bench's subcommands. Nothing says how to install on macOS, WSL2
or Windows, which parts need a container engine, or what hq's API answers. A team taking the
project over has no single place to start, no search, and nothing that checks those pages
still hold together.

#### Decision

MkDocs Material in this repository, rendering `docs/` ([ADR-035](../adr/035-team-handbook-site.md),
which amends ADR-007 for the team handbook only). hq publishes no OpenAPI contract yet, so the
API page documents the routes from the code and no API collection is generated; the collection
comes from the contract once hq publishes it.

#### Behaviour

| Where | Before | After |
|---|---|---|
| repository root | no site | `mkdocs.yml`: navigation over `docs/`, search, light/dark toggle |
| `docs/index.md` | — | the handbook's home: what the army is, where to start |
| `docs/installation.md` | — | Linux, macOS, WSL2 and Windows, the container engine, the first lab run, Docker and Compose |
| `docs/environments-and-tests.md` | — | every setting and secret, terrains and defences, the checks per unit, baselines, CI jobs |
| `docs/cli.md` | — | every `python -m bench` subcommand with what it does, an example and its `--help` |
| `docs/api.md` | — | hq's routes with a tested walk-through, and why there is no collection yet |
| `pyproject.toml` | — | a `docs` extra with pinned MkDocs and Material for MkDocs |
| CI | — | a `docs` job runs `mkdocs build --strict` |

#### Acceptance criteria

- [ ] `pip install -e ".[docs]"` then `mkdocs serve` serves the site locally.
- [ ] `mkdocs build --strict` passes, in CI and locally; `site/` is ignored by git.
- [ ] The navigation reaches the home page, the four handbook pages, the engineering guides,
      the ADRs, the backlog, the vision notes and the handoff document.
- [ ] The theme offers light and dark, and the search finds a word from any page.
- [ ] The installation page gives the exact commands for Linux, macOS and WSL2, says why
      native Windows is not supported for the lab, and shows the lab under Docker Compose.
- [ ] Every subcommand of `python -m bench --help` has a section on the CLI page, and each
      section's help block matches `COLUMNS=100 python -m bench <subcommand> --help`.
- [ ] Every variable of `.env.example`, hq and the console is listed; no secret value appears.
- [ ] Every route of `hq/server.go` is listed, and the walk-through answers as shown against a
      running hq.

#### Out of scope

- Publishing the site on the web: a decision of the owner.
- A single `docker compose up` for the whole army: the terrains are started by the bench.
- The OpenAPI contract, the Scalar reference and a generated API collection (ADR-007, Phase 2).
- The customer site of ADR-007.
