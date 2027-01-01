### ARM-107 — `suntzu`: one command that opens the terminal général

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-84 (terminal général), ARM-106 (CLI reference page) — merged  ·  **Size:** S

#### Why

The owner commands the defence from the terminal général (ARM-84), but getting there means typing
`python -m bench general`: a module path and a subcommand that say "test bench", not "général".
The project's public pages already show `suntzu` and `suntzu --help`. Today neither exists, so
the first command a newcomer copies fails.

#### Decision

An entry point added to the package, not a new behaviour. `pip install` puts a `suntzu` command on
the PATH of the environment; `suntzu` with no argument opens the same général as
`python -m bench general` with its defaults, and every option of `bench general` is accepted by
`suntzu` unchanged. `python -m bench` and all its subcommands, `general` included, stay as they are.

- **One definition of the options.** The arguments of `bench general` move into one function that
  both parsers call; `suntzu` and `bench general` cannot drift apart.
- **One loop.** `suntzu` calls the same handler as `bench general` (`cmd_general`, ADR-030): the
  catalogue, the gate, hq's board and fail closed are reused as they are.
- **The général only.** `suntzu` does not expose the bench's other subcommands (`run`, `episode`,
  `emit`…). Its help says where they are: `python -m bench --help`.
- **Where it lives.** `[project.scripts] suntzu = "bench.run:suntzu"` in `pyproject.toml`, beside
  `main`; no new module unless the implementer finds `run.py` the wrong home, in which case a
  small `bench/suntzu.py` that imports from `run.py`.

#### Behaviour

| Where | Before | After |
|---|---|---|
| shell, after `pip install -e .` | `suntzu: command not found` | `suntzu` opens the général's prompt (`objectif>`) |
| `suntzu --help` | — | usage headed `suntzu`, the général's options, a pointer to `python -m bench --help` |
| `suntzu --plan … --hq …` | — | same behaviour as `python -m bench general --plan … --hq …` |
| `python -m bench general` | opens the général | unchanged |
| `python -m bench --help` | lists `general` | unchanged |
| `README.md`, `docs/cli.md`, `docs/installation.md` | `python -m bench general` | `suntzu` first, `python -m bench general` named as the same thing |

#### Acceptance criteria

- [ ] After `pip install -e .`, a `suntzu` command is on the environment's PATH (Linux, macOS,
      WSL2; the console-script wrapper also covers native Windows, where the lab itself is not
      supported).
- [ ] `suntzu` with no argument runs the général with the defaults of `bench general`
      (`--hq http://localhost:8081`, `--operator general-terminal`, `--threshold MANEUVER`).
- [ ] `suntzu --help` exits 0; its usage line starts with `usage: suntzu`; it lists exactly the
      options of `python -m bench general --help`, and says the bench's other commands are under
      `python -m bench --help`.
- [ ] Every option accepted by `bench general` is accepted by `suntzu` with the same meaning; an
      unknown option is refused by argparse with exit 2, as today.
- [ ] A refusal the général already reports (a machine operator id, a missing required setting such
      as the model endpoint) gives the same message and the same exit code under `suntzu` as under
      `python -m bench general`.
- [ ] Ctrl-C at the prompt ends the session cleanly under both commands: no traceback, exit 130.
      (Today `bench general` prints a traceback on Ctrl-C; this story fixes it once, for both.)
- [ ] `python -m bench general` and every other `python -m bench` subcommand behave as before.
- [ ] `docs/cli.md` gains a `suntzu` section whose help block matches
      `COLUMNS=100 suntzu --help`; `README.md` and `docs/installation.md` show `suntzu`, and
      `mkdocs build --strict` still passes.
- [ ] Tests cover each criterion above.

#### Tests to write first (red)

In `tests/test_suntzu.py`. No network, no model and no hq: the handler is replaced by a spy that
records the parsed arguments, or the général runs with `--plan`, a scripted operator and an
in-memory board, as in `tests/test_general.py`.

| # | Test | Red because |
|---|---|---|
| 1 | `test_suntzu_is_declared_as_a_console_script` (reads `pyproject.toml`, checks `suntzu` points at an importable callable) | no `[project.scripts]` entry |
| 2 | `test_suntzu_with_no_argument_runs_the_general_with_its_defaults` | no `suntzu` entry point |
| 3 | `test_suntzu_help_is_headed_suntzu_and_exits_zero` | no parser named `suntzu` |
| 4 | `test_suntzu_and_bench_general_offer_the_same_options` (compares the two parsers' option sets) | the options are defined inline in `bench general` only |
| 5 | `test_suntzu_help_points_to_the_bench_commands` | no epilog |
| 6 | `test_suntzu_passes_every_option_through_unchanged` (`--hq`, `--operator`, `--threshold`, `--plan`, `--command-file`, `--events-dir`) | no entry point |
| 7 | `test_an_unknown_option_is_refused_with_exit_2` | no entry point |
| 8 | `test_a_refusal_reads_the_same_under_both_commands` (machine operator id) | no entry point |
| 9 | `test_ctrl_c_at_the_prompt_exits_130_without_a_traceback` (both commands) | `KeyboardInterrupt` is not caught |
| 10 | `test_bench_general_is_unchanged` (same parsed defaults as before the refactor) | guards the refactor; green before and after, kept as a regression test |

One manual check, recorded in the PR: in a fresh virtual environment, `pip install -e .`, then
`suntzu --help` and `suntzu --plan contain-foothold:ws2` against a running hq.

#### Tasks

1. Write tests 1 to 10; run them and see 1 to 9 fail for the reason in the table.
2. Move the `general` arguments of `bench/run.py` into one `add_general_arguments(parser)` used
   by the `general` subparser; test 10 stays green.
3. Add `suntzu(argv=None)`: a parser with `prog="suntzu"`, the shared arguments and the epilog,
   calling `cmd_general`; declare it under `[project.scripts]`.
4. Catch `KeyboardInterrupt` around the général's loop, print a one-line goodbye, return 130.
5. Update `README.md`, `docs/installation.md` (the check after install) and `docs/cli.md` (a
   `suntzu` section with its captured help; the `general` section says it is the same command).
6. Run `ruff format --check .`, `ruff check .`, `python -m pytest -q` and `mkdocs build --strict`
   separately; do the manual check; set this story to `done` in the backlog index.

#### Out of scope

- Exposing the bench's other subcommands under `suntzu` (`suntzu run`, `suntzu emit`…): the bench
  stays `python -m bench`; a later story if the owner wants one command for everything.
- A `suntzu --version` flag, shell completion, and packaging outside a virtual environment
  (pipx, Homebrew, a standalone binary).
- Renaming the Python package `armee-ia-bench` or the `bench` module.
- A richer terminal display (Rich, Textual): still pending the owner's choice (ARM-84).
