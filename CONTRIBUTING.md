# Contributing to Armée IA

This guide is the workflow every change follows, from picking a story to shipping
it. The engineering rules live in `AGENTS.md` and `docs/engineering/`; read them
before your first change.

## 1. Branches

| Branch | Role | Who writes to it |
|---|---|---|
| `main` | What runs in production | Release PRs only (`develop` → `main`) |
| `develop` | The next release, always green | Squash-merged story PRs only |
| `arm-<n>-<slug>` | One story | Its author |

Nothing is committed directly to `main` or `develop`.

## 2. One story, one branch, merged before the next

1. Take the next story from `docs/backlog/` and its number `ARM-<n>`.
2. Branch from an up-to-date `develop`:

   ```bash
   git fetch origin develop
   git checkout -b arm-<n>-<slug> origin/develop
   ```

3. Build the story, its tests and its documentation on that branch.
4. Open a **draft** pull request against `develop` early. A coding agent pushes
   the branch and hands you the title and body; you open the PR.
5. **Merge the story into `develop` before starting the next one.** A story is
   finished only when its PR is squash-merged.

**Never stack a story on another unmerged story.** If a story depends on unmerged
work, finish and merge that work first.

**A story that spans repositories** (an `hq` endpoint and the console screen that
uses it in `armee-ia-clients`) has one branch per repository with the same name.
`armee-ia` merges first; the client follows once the contract is on `develop` and
regenerates its typed client from that contract in the same PR.

## 3. What a story contains

Stories live in `docs/backlog/` and use `docs/templates/story.md`:

- **Why** — the problem, in two or three sentences.
- **Decision(s)** — what was chosen and when, when the story needed a choice.
- **Behaviour** — a short table of what changes where.
- **Acceptance criteria** — testable bullets, including edge cases.
- **Out of scope** — what this story deliberately does not do.

A choice with lasting consequences (a new deployable unit, a database, a
language, a contract change, a provider) gets an ADR in `docs/adr/` (template:
`docs/templates/adr.md`).

## 4. Before opening (or marking ready) the pull request

Every check below passes locally; CI runs the same ones and blocks the merge.

```bash
pip install -e ".[dev]"  # once
ruff format .            # then commit the result
ruff check .
python -m pytest -q
# when the change touches an agent, the doctrine, the lab or the bench:
python -m bench run --defense reference --reps 30 --label <version> \
    --baseline results/<previous version>.json
```

Go and Rust checks are listed in `AGENTS.md` §5 once those units exist.

A story that adds or changes a scenario records new baselines (`--defense none`
and `--defense reference`, 30 runs) and compares them with the previous ones: the
gate checks the shared scenarios and lists the new ones. Removing a scenario
refuses the version unless an ADR explains why.

And:

- Tests cover every acceptance criterion, including isolation, forged messages
  and limits the story names.
- Every new environment variable is in `.env.example`, with a safe local default
  where possible.
- Database migrations are additive; a merged migration is never edited.
- Contracts (`proto/`, OpenAPI) change additively; generated code is regenerated
  with its tool, never edited by hand.
- Third-party code or a new dependency names its licence in the PR. MIT, BSD and
  Apache-2.0 may be embedded; GPL and AGPL stay separate services or inspiration.
- Dead code left behind by the change is removed.

## 5. Commits and pull requests

- **Commits:** Conventional Commits, `<type>(<scope>): <description>`, a body
  that explains *what changed and why*, and a `Refs: ARM-<n>` trailer.
  Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `perf`, `build`.
  Scopes are the repository's top-level units: `lab`, `bench`, `doctrine`,
  `proto`, `guard`, `patrol`, `decoys`, `hq`, `general`, `deploy`, `adr`, `repo`.
- **PR title** = the squash commit title.
- **PR body** follows `.github/pull_request_template.md`.
- **No AI authorship trace** in commits, PRs, comments or file headers.
- Keep PRs reviewable in one sitting. When a story is too big, split it by layer
  or by feature slice, each part mergeable alone.

## 6. Review and merge

1. CI is green on the latest commit.
2. Every review thread is answered: fixed (name the commit) or explained.
3. Mark the PR ready and **squash-merge** into `develop`; delete the branch.
4. Only then start the next story from the updated `develop`.

A failing check is fixed at its root cause. Never skip, disable or quarantine a
test to get green; never push an empty commit to re-trigger CI.

## 7. Releasing

1. Open a release PR `develop` → `main` listing the stories it ships, the
   migrations, the new variables and the bench report of the release candidate.
2. When CI is green, merge it with a **merge commit**.
3. Order: contracts and `hq` first, wait for the post-deploy verification, then
   agents and clients.
4. Confirm the production deploy succeeded before announcing the release.
5. If production breaks, roll back first, then fix forward through the normal
   workflow.

## 8. Security rules specific to this project

- Never commit secrets, real credentials or customer data, even in tests.
- Attack scripts and offensive tools live only in `lab/` and target only the
  lab's own machines (`10.66.0.0/16`). Never point them at a network without
  written authorisation.
- No real malware, ever: use MITRE Caldera, Atomic Red Team and public datasets.

## 9. Definition of done

- [ ] Acceptance criteria met and tested
- [ ] Checks green locally and in CI
- [ ] Bench report attached when an agent, the doctrine, the lab or the bench changed
- [ ] Docs updated (story, ADR, README, `.env.example`) when behaviour changed
- [ ] Squash-merged into `develop`, branch deleted
