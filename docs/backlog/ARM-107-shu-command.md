### ARM-107 — `shu`: one command that opens the terminal général

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-84 (terminal général), ARM-106 (CLI reference page), ARM-108 (product named shù) — merged  ·  **Size:** S

#### Why

The owner commands the defence from the terminal général (ARM-84), but getting there means typing
`python -m bench general`: a module path and a subcommand that say "test bench", not "général".
The project's public pages already show `shu` and `shu --help`. Today neither exists, so
the first command a newcomer copies fails.

#### Decision

An entry point added to the package, not a new behaviour. `pip install` puts a `shu` command on
the PATH of the environment; `shu` with no argument opens the same général as
`python -m bench general` with its defaults, and every option of `bench general` is accepted by
`shu` unchanged. `python -m bench` and all its subcommands, `general` included, stay as they are.

- **One definition of the options.** The arguments of `bench general` move into one function that
  both parsers call; `shu` and `bench general` cannot drift apart.
- **One loop.** `shu` calls the same handler as `bench general` (`cmd_general`, ADR-030): the
  catalogue, the gate, hq's board and fail closed are reused as they are.
- **The général only.** `shu` does not expose the bench's other subcommands (`run`, `episode`,
  `emit`…). Its help says where they are: `python -m bench --help`.
- **Where it lives.** `[project.scripts] shu = "bench.run:shu"` in `pyproject.toml`, beside
  `main`; no new module unless the implementer finds `run.py` the wrong home, in which case a
  small `bench/shu.py` that imports from `run.py`.

#### Behaviour

| Where | Before | After |
|---|---|---|
| shell, after `pip install -e .` | `shu: command not found` | `shu` opens the général's prompt (`objectif>`) |
| `shu --help` | — | usage headed `shu`, the général's options, a pointer to `python -m bench --help` |
| `shu --plan … --hq …` | — | same behaviour as `python -m bench general --plan … --hq …` |
| `python -m bench general` | opens the général | unchanged |
| `python -m bench --help` | lists `general` | unchanged |
| `README.md`, `docs/cli.md`, `docs/installation.md` | `python -m bench general` | `shu` first, `python -m bench general` named as the same thing |

#### Acceptance criteria

- [x] After `pip install -e .`, a `shu` command is on the environment's PATH (Linux, macOS,
      WSL2; the console-script wrapper also covers native Windows, where the lab itself is not
      supported).
- [x] `shu` with no argument runs the général with the defaults of `bench general`
      (`--hq http://localhost:8081`, `--operator general-terminal`, `--threshold MANEUVER`).
- [x] `shu --help` exits 0; its usage line starts with `usage: shu`; it lists exactly the
      options of `python -m bench general --help`, and says the bench's other commands are under
      `python -m bench --help`.
- [x] Every option accepted by `bench general` is accepted by `shu` with the same meaning; an
      unknown option is refused by argparse with exit 2, as today.
- [x] A refusal the général already reports (a machine operator id, a missing required setting such
      as the model endpoint) gives the same message and the same exit code under `shu` as under
      `python -m bench general`.
- [x] Ctrl-C at the prompt ends the session cleanly under both commands: no traceback, exit 130.
      (Today `bench general` prints a traceback on Ctrl-C; this story fixes it once, for both.)
- [x] `python -m bench general` and every other `python -m bench` subcommand behave as before.
- [x] `docs/cli.md` gains a `shu` section whose help block matches
      `COLUMNS=100 shu --help`; `README.md` and `docs/installation.md` show `shu`, and
      `mkdocs build --strict` still passes.
- [x] Tests cover each criterion above.

#### Tests to write first (red)

In `tests/test_shu.py`. No network, no model and no hq: the handler is replaced by a spy that
records the parsed arguments, or the général runs with `--plan`, a scripted operator and an
in-memory board, as in `tests/test_general.py`.

| # | Test | Red because |
|---|---|---|
| 1 | `test_shu_is_declared_as_a_console_script` (reads `pyproject.toml`, checks `shu` points at an importable callable) | no `[project.scripts]` entry |
| 2 | `test_shu_with_no_argument_runs_the_general_with_its_defaults` | no `shu` entry point |
| 3 | `test_shu_help_is_headed_shu_and_exits_zero` | no parser named `shu` |
| 4 | `test_shu_and_bench_general_offer_the_same_options` (compares the two parsers' option sets) | the options are defined inline in `bench general` only |
| 5 | `test_shu_help_points_to_the_bench_commands` | no epilog |
| 6 | `test_shu_passes_every_option_through_unchanged` (`--hq`, `--operator`, `--threshold`, `--plan`, `--command-file`, `--events-dir`) | no entry point |
| 7 | `test_an_unknown_option_is_refused_with_exit_2` | no entry point |
| 8 | `test_a_refusal_reads_the_same_under_both_commands` (machine operator id) | no entry point |
| 9 | `test_ctrl_c_at_the_prompt_exits_130_without_a_traceback` (both commands) | `KeyboardInterrupt` is not caught |
| 10 | `test_bench_general_is_unchanged` (same parsed defaults as before the refactor) | guards the refactor; green before and after, kept as a regression test |

One manual check, recorded in the PR: in a fresh virtual environment, `pip install -e .`, then
`shu --help` and `shu --plan contain-foothold:ws2` against a running hq.

#### Tasks

1. Write tests 1 to 10; run them and see 1 to 9 fail for the reason in the table.
2. Move the `general` arguments of `bench/run.py` into one `add_general_arguments(parser)` used
   by the `general` subparser; test 10 stays green.
3. Add `shu(argv=None)`: a parser with `prog="shu"`, the shared arguments and the epilog,
   calling `cmd_general`; declare it under `[project.scripts]`.
4. Catch `KeyboardInterrupt` around the général's loop, print a one-line goodbye, return 130.
5. Update `README.md`, `docs/installation.md` (the check after install) and `docs/cli.md` (a
   `shu` section with its captured help; the `general` section says it is the same command).
6. Run `ruff format --check .`, `ruff check .`, `python -m pytest -q` and `mkdocs build --strict`
   separately; do the manual check; set this story to `done` in the backlog index.

#### Out of scope

- Exposing the bench's other subcommands under `shu` (`shu run`, `shu emit`…): the bench
  stays `python -m bench`; a later story if the owner wants one command for everything.
- A `shu --version` flag, shell completion, and packaging outside a virtual environment
  (pipx, Homebrew, a standalone binary).
- Renaming the `bench` module (the package itself is `shu-bench` since ARM-108).
- A richer terminal display (Rich, Textual): still pending the owner's choice (ARM-84).
