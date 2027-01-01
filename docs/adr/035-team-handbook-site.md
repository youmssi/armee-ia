# ADR-035: a team handbook site in this repository, built with MkDocs Material

- **Status:** accepted
- **Date:** 2027-01-01
- **Story:** ARM-106
- **Amends:** ADR-007's consequence "no documentation tooling enters this repository", for the
  team handbook only. ADR-007 still governs the customer site (Fumadocs in `armee-ia-clients`)
  and the Scalar API reference.

## Context

A team that takes over `armee-ia` today has to assemble the way in from several places: the
README's quick start, `AGENTS.md` §5 for the checks, `.env.example` for the settings, the
`bench/`, `lab/` and `hq/` READMEs for each unit, and the `--help` of about twenty-five
`python -m bench` subcommands. Nothing says how to install on macOS, WSL2 or Windows, which
parts need Docker, or what the hq API looks like from a client.

ADR-007 planned one documentation site, a Fumadocs app in `armee-ia-clients`, for customers,
integrators and researchers, starting with the clients repository (Phase 6). That repository
does not exist yet, and its audience is not the team that installs, runs and changes the army.
Until it exists, ADR-007 says the Markdown in this repository is the documentation.

## Options considered

1. **Markdown only, as ADR-007 says.** No new tool. Cons: no navigation, no search, and
   nothing checks that the install and CLI pages still build or link; the handbook stays a set
   of READMEs.
2. **Start the Fumadocs site now in `armee-ia-clients`.** The site ADR-007 chose. Cons: it
   creates a repository and a Node toolchain ahead of Phase 6, for pages whose readers run
   Python and Docker, and it still needs this repository's guides pulled in at build time.
3. **MkDocs Material in this repository, over `docs/`.** A `mkdocs.yml` at the root renders
   the Markdown already under `docs/` (ADRs, backlog, engineering guides) plus the handbook
   pages, with navigation, search and a light/dark theme. It installs with `pip`, next to the
   bench, and CI builds it strictly. Cons: one more tool in the repository; Material for MkDocs
   is in maintenance mode since its authors moved to Zensical, which reads the same
   `mkdocs.yml`.

## Decision

Option 3. The handbook is for the team: install, run the bench and hq, configure, test, and
the CLI and API reference. It lives in `docs/`, is written in English (ADR-006) and is built by
`mkdocs build --strict` in CI, so a page that breaks the build or the navigation blocks the
merge. The customer site of ADR-007 is unchanged: when it is built, it pulls these pages in
rather than copying them.

## Consequences

- `pip install -e ".[docs]"` then `mkdocs serve` shows the handbook at
  <http://127.0.0.1:8000>; `mkdocs build --strict` writes it to `site/`, which is ignored.
- The existing Markdown under `docs/` appears in the site as it is. Its links to files outside
  `docs/` (`../bench/…`, `../ARCHITECTURE.md`) work on GitHub but not in the site, so the build
  reports them as information instead of failing; new handbook pages link to code through the
  repository URL.
- Pinned versions, MkDocs 1.6 (BSD-2-Clause) and Material for MkDocs 9.8 (MIT). Revisit when
  Material stops receiving fixes: moving to Zensical is a dependency swap over the same config.
- Publishing the site on the web (GitHub Pages or elsewhere) is a separate decision of the
  owner; this ADR only builds it.
