### ARM-108 — The product is named shù, its command `shu`

**Type:** chore  ·  **Repos:** armee-ia  ·
**Dependencies:** none  ·  **Size:** S

#### Why

The owner renamed the product **shù**, the Ghomala' word for war. The repository still shows
the old name on every page a newcomer reads (README, handbook, console title, the terrain map) and
in the names a user types or sees in Docker (compose projects, images). The planned command was
`suntzu`; it becomes `shu`.

#### Decision

- **Display name `shù`, typed name `shu`.** Pages, titles and the logo's label say `shù`. Anything a
  user types or a tool parses (the command, the Python distribution, compose projects, images,
  file names, identifiers) says `shu`: plain ASCII, no accent to type in a terminal.
- **Sun Tzu stays.** The doctrine is still Sun Tzu's *Art of War*; only the planned command name
  changes. The words *army* / *armée* stay where they describe the hierarchy of units.
- **Renamed now** (nothing outside this repository depends on them):

| What | Before | After |
|---|---|---|
| product name in README, handbook, console, terrain map, logo label | Armée IA | shù |
| Python distribution (`pyproject.toml`) | `armee-ia-bench` | `shu-bench` |
| signing library (`security/python/`) | `armee_security` | `shu_security` |
| console package (`console/package.json`) | `armee-console` | `shu-console` |
| compose projects | `armee-ia-lab`, `armee-ia-real` | `shu-lab`, `shu-real` |
| real-terrain images | `armee-real/workstation`, `/guard`, `/patrol` | `shu-real/…` |
| guard's nftables table | `armee_guard` | `shu_guard` |
| Caldera adversary and ability files, operation name prefix | `armee-real-pivot.yml`, `armee-0N.yml`, `armee-` | `shu-real-pivot.yml`, `shu-0N.yml`, `shu-` |
| planned command (ARM-107) | `suntzu` | `shu` |

- **Kept for now, on purpose:**
  - **The GitHub repository names** (`youmssi/armee-ia`, `armee-ia-clients`), the Go module path
    `github.com/youmssi/armee-ia` and every URL built on them. They follow the repositories: once
    the owner renames them on GitHub (old URLs redirect), a follow-up changes the module path and
    the links in one commit.
  - **The wire contract `armee.v1`** (`proto/armee/v1/`, `gen/python/armee`). The package name is
    part of every signed envelope's `Any` type URL and `buf breaking` guards it; renaming it is a
    contract break. It changes only with a `shu.v1` contract and a migration, in its own story.
  - **Story headers** (`Repos: armee-ia`) name the repository, not the product.

#### Behaviour

| Where | Before | After |
|---|---|---|
| README, handbook title, console tab title, terrain map heading | Armée IA | shù |
| `docker compose ls` during a run | `armee-ia-lab` / `armee-ia-real` | `shu-lab` / `shu-real` |
| `pip install -e .` | installs `armee-ia-bench` | installs `shu-bench` |

#### Acceptance criteria

- [ ] No page, title or label outside `gen/` shows "Armée IA"; the README says what shù means and
      that the command is `shu`.
- [ ] Every identifier in the table above is renamed everywhere it is used; nothing still refers to
      the old name (`rg -i 'armee_security|armee-real|armee-ia-lab|armee-ia-real|armee_guard|armee-console|suntzu'` is empty).
- [ ] The wire contract, the Go module path and the repository URLs are unchanged.
- [ ] `ruff format --check .`, `ruff check .`, `python -m pytest -q`, `cargo test` (guard) and
      `mkdocs build --strict` pass; the console builds.

#### Out of scope

- Renaming the GitHub repositories and then the Go module path and links (owner's action first).
- A `shu.v1` wire contract.
- The `shu` command itself (ARM-107) and what it shows at launch (ARM-109).
