### ARM-1 — Bring the repository onto the engineering playbook

**Type:** chore  ·  **Repos:** armee-ia  ·
**Dependencies:** none  ·  **Size:** M

#### Why

The repository is empty. Before any code, every contributor (human or tool) needs
the same workflow, the same architecture and the same rules, so that the first
stories land consistently and no decision is taken twice.

#### Decision

- Ticket key `ARM`; branches `main`, `develop`, `arm-<n>-<slug>`; squash-merge into
  `develop`, merge commit for releases.
- Army in this repository; web and mobile clients in `armee-ia-clients` (ADR-001).
- `hq` is a Go modular monolith; `general` a separate optional unit (ADR-002).
- Engineering docs in English, doctrine in French (ADR-006).

#### Behaviour

| Where | Before | After |
|---|---|---|
| Repository root | licence only | `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`, `README.md` |
| `docs/` | — | engineering guides, ADR-001…006, backlog, templates |
| CI | none | hygiene checks on every pull request |

#### Acceptance criteria

- [ ] `AGENTS.md` states the hard rules, the checks and the repository map.
- [ ] `CONTRIBUTING.md` describes branches, stories, commits, review, release.
- [ ] `ARCHITECTURE.md` shows every deployable unit and the `hq` modules, and
      states that `general` and the clients are separate units.
- [ ] ADR-001…006 follow the template and are indexed.
- [ ] CI fails a pull request whose title is not a Conventional Commit with an
      allowed type, whose commits lack a `Refs: ARM-<n>` trailer, or whose title,
      body or commit messages carry an authorship trace.
- [ ] `develop` exists and is the default target for story pull requests.

#### Out of scope

- Any code: the lab, bench and doctrine arrive in ARM-2.
- Branch protection rules (set in the repository settings by the owner).
