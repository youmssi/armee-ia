# Installation

What you need depends on what you work on. The bench and the lab are the core: every other
unit is optional until your story touches it.

| To work on | You need |
|---|---|
| the bench, the lab, the doctrine (the core) | Git, Python 3.11 or newer (CI uses 3.12), Docker with Compose v2 **or** Podman with `podman compose` |
| the unit tests only | Git and Python; no container engine |
| `hq` | Go 1.24 or newer |
| the agents (`guard`, `patrol`) | Rust stable, with `rustfmt` and `clippy` |
| the console | Node.js 22 and npm |
| the contracts in `proto/` | [buf](https://buf.build) 1.47 or newer |
| this handbook | Python (the `docs` extra) |

The lab runs on Linux containers. On macOS the container engine runs them in its own Linux
virtual machine; on Windows, use WSL2. CI runs on Ubuntu, so Linux is the reference platform.

## 1. Install the tools

=== "Linux (Debian, Ubuntu)"

    ```bash
    sudo apt update
    sudo apt install -y git python3 python3-venv python3-pip
    python3 --version                      # 3.11 or newer
    ```

    Docker Engine with the Compose plugin, from Docker's own repository (the steps for each
    distribution are on [docs.docker.com/engine/install](https://docs.docker.com/engine/install/)).
    Then let your user run it without `sudo`, and open a new session:

    ```bash
    sudo usermod -aG docker "$USER"
    docker compose version                 # Docker Compose version v2 or newer
    ```

    Or Podman instead of Docker:

    ```bash
    sudo apt install -y podman podman-compose
    podman compose version
    ```

    The lab's containers run as your own user (never root), so rootless Podman works.

=== "macOS"

    With [Homebrew](https://brew.sh):

    ```bash
    brew install git python@3.12
    python3.12 --version
    ```

    A container engine: [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/),
    or Podman:

    ```bash
    brew install podman podman-compose
    podman machine init && podman machine start
    podman compose version
    ```

    Use `python3.12` where this handbook writes `python3` when you create the virtual
    environment below.

=== "Windows (WSL2)"

    The lab does not run on native Windows: the bench hands your Unix user id to the
    containers, which Windows does not have. Work inside WSL2 instead. In PowerShell, as
    administrator:

    ```powershell
    wsl --install -d Ubuntu-24.04
    ```

    Restart, open **Ubuntu**, then follow the **Linux** tab inside it. For the container
    engine, either install Docker Engine inside Ubuntu as on Linux, or install Docker Desktop
    on Windows and turn on **Settings › Resources › WSL integration** for Ubuntu.

    Clone the repository inside the Linux file system (`~/armee-ia`), not under `/mnt/c`:
    the lab bind-mounts its folders into the containers and writes files as your user, which
    the Windows drive does not handle reliably.

=== "Windows (native)"

    Native Windows is not supported for the lab. Install WSL2 (see the **Windows (WSL2)**
    tab) and run everything from the Ubuntu shell. Editors such as VS Code can open the WSL
    folder directly, so you keep your Windows tools.

Optional tools, when your story needs them:

- **Go** 1.24+: [go.dev/doc/install](https://go.dev/doc/install).
- **Rust**: `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh`, then
  `rustup component add rustfmt clippy`.
- **Node.js 22**: [nodejs.org](https://nodejs.org/en/download) or your version manager.
- **buf**: [buf.build/docs/installation](https://buf.build/docs/installation).

## 2. Get the code and install the bench

```bash
git clone https://github.com/youmssi/armee-ia.git
cd armee-ia
git switch develop                 # the working branch; main holds releases
python3 -m venv .venv
source .venv/bin/activate          # on every new shell
pip install -e ".[dev]"            # bench, lab helpers, pytest, ruff
```

Add the handbook tools when you write documentation:

```bash
pip install -e ".[dev,docs]"
```

## 3. Check the installation

```bash
python -m pytest -q                # unit tests, no containers
python -m bench --help             # the CLI answers
shu --help                         # the terminal général's command (same as python -m bench general)
python -m bench catalogue          # an offline command: renders and checks the catalogue
```

Then a short run in the lab, which needs the container engine. The bench writes the compose
file's settings, starts the lab, replays the attacks, stops the lab and writes the results:

```bash
python -m bench run --defense none      --reps 3 --seed 1 --label try-none
python -m bench run --defense reference --reps 3 --seed 1 --label try-reference \
    --baseline results/try-none.json
```

The report lands in `reports/try-reference.md`. With Podman, add `--engine podman` to both
commands. Files labelled `try-*`, `smoke-*` and `ci-*` are scratch and ignored by git.

The first run pulls `python:3.12-alpine`; every network of the lab is `internal`, so nothing
in it reaches the internet.

## With Docker

There is no single `docker compose up` for the whole army yet: each terrain is started by the
bench, which prepares its runtime folders and settings first.

| What | Started by | Compose file |
|---|---|---|
| the synthetic lab (the CI gate) | `python -m bench run` | `lab/compose.yaml`, project `shu-lab` |
| the real terrain (release benchmark) | `python -m bench run --terrain real` | `lab/real/compose.yaml` |

Both files are generated from `lab/shared/topology.json` by `python -m bench compose`
(`--real` for the real terrain); never edit them by hand. To look inside a running lab, keep it
up after the run and use Compose directly:

```bash
python -m bench run --defense reference --reps 1 --seed 1 --label try-keep --keep-lab
docker compose -p shu-lab ps
docker compose -p shu-lab logs -f defender
docker compose -p shu-lab down
```

With Podman, replace `docker compose` by `podman compose`.

To read this handbook without installing Python packages, serve it from the Material for
MkDocs image:

```bash
docker run --rm -it -p 8000:8000 -v "${PWD}:/docs" squidfunk/mkdocs-material:9.8.3
```

## The other units

=== "hq"

    ```bash
    go run ./hq/cmd/hq                  # listens on :8081
    curl -s localhost:8081/v1/healthz
    ```

    Settings and the API: [Environments and tests](environments-and-tests.md) and the
    [hq API](api.md).

=== "Console"

    ```bash
    cd console
    npm ci
    npm run dev                         # http://localhost:3000
    ```

    Set `NEXT_PUBLIC_HQ_URL=http://localhost:8081` to follow hq's live runs; unset, the
    console replays the captured episodes only.

=== "Agents"

    ```bash
    cd agents
    cargo build
    cargo test
    ```

    The guard enforces isolation orders on the real terrain only, as a sidecar with
    `NET_ADMIN` (ADR-011); `bench run --terrain real` builds and starts it.
