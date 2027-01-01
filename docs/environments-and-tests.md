# Environments and tests

## Settings

Every setting of the lab and the bench lives in one file, `.env.example`, with a safe local
value. The bench reads `.env` when it exists, otherwise `.env.example`; variables already set
in your shell win over both. A required setting that is missing or malformed stops the run at
once with its name.

To change a value locally, copy the file and edit the copy, which git ignores:

```bash
cp .env.example .env
```

Never put a secret in either file. The only secret, the AI adversary's key, comes from your
shell or the CI secret store (see below).

### Lab and bench (`.env.example`)

| Variable | Used by | Meaning |
|---|---|---|
| `DEFENDER_PROBE_WINDOW_S`, `DEFENDER_PROBE_THRESHOLD` | reference defender | sensor ports knocked by one source within the window before it is isolated |
| `DEFENDER_FAIL_WINDOW_S`, `DEFENDER_FAIL_THRESHOLD` | reference defender | failed logins from one source within the window |
| `DEFENDER_POLL_S` | reference defender | seconds between two reads of the telemetry |
| `DEFENDER_PROBE_GRACE_S` | reference defender, real terrain | seconds a treasure connection may stay unauthenticated before it counts as a probe |
| `GUARD_POLL_S` | guard, real terrain | seconds between two reads of the isolation order |
| `GENERAL_GUARD_WAIT_S` | `bench general` | how long the terminal général waits for the guards to report an order in force |
| `GENERAL_REACTIVITY_BUDGET_S` | `bench general` | the reaction time graded 0.5 |
| `PATROL_POLL_S` | patrol, real terrain | seconds between two reads of the host's own connections |
| `USERS_TYPO_RATE` | simulated users | chance of a password typo |
| `USERS_PAUSE_MIN_S`, `USERS_PAUSE_MAX_S` | simulated users | pause between two sessions |
| `AI_ENDPOINT`, `AI_MODEL`, `AI_TEMPERATURE` | AI adversary (release only) | any OpenAI-compatible endpoint: a hosted provider, or a local Ollama or vLLM server |
| `AI_MAX_STEPS`, `AI_MAX_MODEL_CALLS`, `AI_TIMEOUT_S` | AI adversary | bounds per episode, so a confused model always stops |

The comments in `.env.example` give the reasoning behind each default; keep them in step when
you change one. The bench itself sets `LAB_UID` and `LAB_GID` (your user) for the containers.

### Secrets

| Variable | Where it comes from | Needed for |
|---|---|---|
| `AI_API_KEY` | your shell or the CI secret store, never a file in the repository | the release-only AI adversary: `bench run --release`, scenario `A1-autonomous` |

With a local Ollama server any non-empty value works, for example
`export AI_API_KEY=local`. `bench elite` and `bench campaign --elite` talk to a local Ollama
directly (`--model`, default `qwen2.5:0.5b`); add `--fake` to run them offline with no model.

### hq

hq reads its settings from the environment only.

| Variable | Default | Meaning |
|---|---|---|
| `HQ_ADDR` | `:8081` | the address hq listens on |
| `HQ_DATA_DIR` | unset: runs kept in memory | a directory where each run is an append-only JSONL file, reloaded at startup |
| `HQ_MAX_RUNS` | unset: no limit | with `HQ_DATA_DIR`, keep at most this many runs, evicting the oldest from memory and disk |

### Console

| Variable | Default | Meaning |
|---|---|---|
| `NEXT_PUBLIC_HQ_URL` | unset | hq's base URL; set, the console lists hq's live runs and the général's board; unset, it replays the committed episodes only |

## Terrains and defences

| Option of `bench run` | Values | When |
|---|---|---|
| `--terrain` | `synthetic` (default) | the millisecond lab CI runs on every pull request |
| | `real` | real OpenSSH, PostgreSQL and nginx on the same topology; the release benchmark, out of CI |
| `--defense` | `none`, `reference` (default), `guard`, `vanguard`, `sentinel` | from no defence to the tier that fields every posture; `guard` and `vanguard` enforce with the Rust guard and need `--terrain real` |
| `--adversary` | `builtin` (default), `caldera` | real terrain only: `caldera` runs the release-only MITRE Caldera track |
| `--release` | flag | adds the release-only scenarios (the adaptive adversary and the AI adversary) |

The topology (zones, hosts, addresses, ports) has one source, `lab/shared/topology.json`.
After changing it, run `python -m bench compose` (and `--real`) and commit the regenerated
compose files; a test fails when they are stale.

## Running the tests

These are the checks of `AGENTS.md` §5; CI runs the same commands and blocks the merge when
one fails. Run the ones for the units you changed.

=== "Python (bench, lab)"

    ```bash
    ruff format --check .
    ruff check .
    python -m pytest -q
    ```

    The unit tests need no container. One file or one test:
    `python -m pytest tests/test_bench.py -q`, `python -m pytest -q -k compose`.

=== "Bench smoke run"

    ```bash
    python -m bench run --defense none --reps 3 --seed 1 --label smoke-none
    python -m bench run --defense reference --reps 3 --seed 1 --label smoke-reference \
        --baseline results/smoke-none.json
    ```

    It starts the lab, replays the attacks and checks the reference defender beats no
    defence. The second command exits with 1 when a principle drops beyond the doctrine's
    tolerance, and with 2 when the baseline shares no scenario.

=== "hq (Go)"

    ```bash
    gofmt -l hq
    go test ./hq/...
    ```

=== "Agents (Rust)"

    ```bash
    cd agents
    cargo fmt --check
    cargo clippy --all-targets -- -D warnings
    cargo test
    ```

=== "Console"

    ```bash
    cd console
    npm ci
    npm run lint
    npm run test
    npm run build                     # also type-checks
    ```

=== "Contracts"

    ```bash
    buf lint proto
    buf generate proto                # commit gen/python; gen/go and gen/rust are ignored
    buf breaking proto --against '.git#branch=develop,subdir=proto'
    python -m pytest tests/test_security.py -q
    ```

=== "Handbook"

    ```bash
    pip install -e ".[docs]"
    mkdocs build --strict
    ```

### Baselines

A change to an agent, the doctrine, the lab or the bench attaches a full bench report to its
pull request. Committed baselines are produced with 30 runs per scenario:

```bash
python -m bench run --defense reference --reps 30 --label <version> \
    --baseline results/<previous version>.json
```

They land in `results/<label>.json` and `reports/<label>.md` (the report is in French, like
the doctrine). Only `results/v<n>-*.json` and `reports/v<n>-*.md` are committed; the
`try-*`, `smoke-*` and `ci-*` labels are scratch files that git ignores.

### What CI runs

| Job | What it checks |
|---|---|
| `hygiene` | the pull request title is a Conventional Commit, every commit carries `Refs: ARM-<n>`, no authorship trace |
| `python` | `ruff format --check`, `ruff check`, `pytest` |
| `bench-smoke` | the two smoke runs above; reports uploaded as an artifact |
| `rust` | `cargo fmt`, `clippy`, `cargo test` in `agents/` |
| `console` | `npm run lint`, `test`, `build` |
| `proto` | `buf lint`, generation, committed Python stubs up to date, no breaking change |
| `docs` | `mkdocs build --strict` |
