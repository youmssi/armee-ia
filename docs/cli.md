# CLI reference

The terminal général has its own command, `shu` (below). Everything else the bench does goes
through `python -m bench`. Both are installed with `pip install -e ".[dev]"`. Each subcommand prints its own help with `--help`; the blocks
below are that output, captured at a 100-column terminal.

```text
$ python -m bench --help
usage: bench [-h]
             {run,score,compose,view,catalogue,explore,plan,promote,train,assault,fuse,correlate,fusion,capacity,autonomy,campaign,console-data,capabilities,defense-catalogue,defender-grades,liaisons,elite,episode,emit,general} ...

positional arguments:
  {run,score,compose,view,catalogue,explore,plan,promote,train,assault,fuse,correlate,fusion,capacity,autonomy,campaign,console-data,capabilities,defense-catalogue,defender-grades,liaisons,elite,episode,emit,general}
    run                 replay the scenarios in the lab
    score               re-score a results file
    compose             regenerate the compose file from the topology
    view                render the terrain map (console) to a standalone HTML file
    catalogue           render the catalogue of combat methods and check it
    explore             proposer (a): search a tactic on a synthetic terrain
    plan                proposer (b): discover the attack chain via the catalogue
    promote             validate a method on the real terrain and graduate it
    train               train a unit on the playbook; its competency grows
    assault             mount an assault; escalate the hard methods to the elite
    fuse                the fusion payoff: a confirmed flow raises partial fragments (ARM-95)
    correlate           join two patrols' halves of an in-lab flow into one exchange (ARM-94)
    fusion              report hq's reconstituted picture: fragments confirmed vs partial (ARM-93)
    capacity            report how much the implant carried out across a command blackout
    autonomy            report the implant's autonomy under a command blackout
    campaign            close the loop: a unit discovers and trains its gaps
    console-data        write the console's competency snapshot JSON
    capabilities        the capability registry; check every one trains
    defense-catalogue   render the defender's methods; check it sound
    defender-grades     grade each defense tier on its eligible measures
    liaisons            render the liaisons into the treasure (bridges the pivot rides)
    elite               proposer (c): the elite LLM proposes; the gate decides
    episode             capture each scenario once, whole, for the console
    emit                stream a captured episode to hq as a live run (ADR-025)
    general             the terminal général: objective, strategy, approvals

options:
  -h, --help            show this help message and exit
```

## Lab runs and scoring

These drive the lab and the scoreboard. `run`, `episode` and `promote` start containers (Docker or Podman); the others read files.

### run

Replays the scenarios in the lab, scores the doctrine and, with `--baseline`, gates the version: exit 1 when a principle drops beyond the tolerance, 2 when the baseline shares no scenario. Defaults: `--defense reference`, `--terrain synthetic`, `--engine docker`, `--reps 30`, `--settle 2.0`, a random `--seed`. Writes `results/<label>.json` and `reports/<label>.md`. `guard` and `vanguard` need `--terrain real`.

```bash
python -m bench run --defense reference --reps 3 --seed 1 --label try-reference
```

```text
$ python -m bench run --help
usage: bench run [-h] [--defense {none,reference,guard,vanguard,sentinel}]
                 [--terrain {synthetic,real}] [--engine {docker,podman}] [--reps REPS]
                 --label LABEL [--scenario SCENARIO] [--seed SEED] [--settle SETTLE]
                 [--baseline BASELINE] [--keep-lab] [--release] [--adversary {builtin,caldera}]

options:
  -h, --help            show this help message and exit
  --defense {none,reference,guard,vanguard,sentinel}
  --terrain {synthetic,real}
                        synthetic lab (CI gate) or the real-services terrain (ADR-009)
  --engine {docker,podman}
  --reps REPS
  --label LABEL
  --scenario SCENARIO   only this scenario (repeatable)
  --seed SEED           first seed (random by default)
  --settle SETTLE       seconds to wait after the attack
  --baseline BASELINE   results of the previous version
  --keep-lab            leave the lab running
  --release             include release-only (AI) scenarios
  --adversary {builtin,caldera}
                        real terrain only: 'caldera' runs the release-only MITRE Caldera track
                        (ADR-010)
```

### score

Re-scores a results file without running the lab, optionally against a baseline, and writes its report again to `reports/<label>.md`.

```bash
python -m bench score results/v0-reference.json --baseline results/v0-none.json
```

```text
$ python -m bench score --help
usage: bench score [-h] [--baseline BASELINE] results

positional arguments:
  results

options:
  -h, --help           show this help message and exit
  --baseline BASELINE
```

### compose

Regenerates `lab/compose.yaml` from `lab/shared/topology.json`; `--real` regenerates `lab/real/compose.yaml`. Commit the result.

```bash
python -m bench compose && python -m bench compose --real
```

```text
$ python -m bench compose --help
usage: bench compose [-h] [--real]

options:
  -h, --help  show this help message and exit
  --real      the real terrain (lab/real/compose.yaml)
```

### episode

Captures each scenario once, whole (its timeline, not only the score), to `episodes/<defense>-<scenario>.json` for the console; with `--terrain real`, to `episodes/real-<defense>-<scenario>.json`.

```bash
python -m bench episode --defense reference --scenario R3-pivot --seed 1
```

```text
$ python -m bench episode --help
usage: bench episode [-h] [--defense {none,reference,guard,vanguard,sentinel}]
                     [--terrain {synthetic,real}] [--scenario SCENARIO] [--seed SEED]
                     [--settle SETTLE] [--engine {docker,podman}] [--keep-lab]

options:
  -h, --help            show this help message and exit
  --defense {none,reference,guard,vanguard,sentinel}
  --terrain {synthetic,real}
                        synthetic lab or the real-services terrain (ADR-009); real captures a real
                        attack
  --scenario SCENARIO   only this scenario (repeatable)
  --seed SEED           seed (random by default)
  --settle SETTLE       seconds to wait after the attack
  --engine {docker,podman}
  --keep-lab            leave the lab running
```

### emit

Streams a captured episode to hq as a live run, paced by its own timestamps. Needs a running hq. Defaults: `--hq http://localhost:8081`, `--speed 1.0`.

```bash
python -m bench emit episodes/none-R3-pivot.json --hq http://localhost:8081 --speed 8
```

```text
$ python -m bench emit --help
usage: bench emit [-h] [--hq HQ] [--speed SPEED] episode

positional arguments:
  episode        path to an episodes/*.json file

options:
  -h, --help     show this help message and exit
  --hq HQ        hq base URL
  --speed SPEED  playback speed (1.0 = real time)
```

### view

Renders the terrain map to one self-contained HTML file. Default `--out reports/terrain.html`.

```bash
python -m bench view --out reports/terrain.html
```

```text
$ python -m bench view --help
usage: bench view [-h] [--out OUT]

options:
  -h, --help  show this help message and exit
  --out OUT   output HTML path (repo-relative)
```

## Command

The général's command loop (ADR-029, ADR-030, ADR-034).

### shu

The terminal général in one command (ARM-107): the same loop and the same options as
`python -m bench general`, below. The bench's other commands stay under `python -m bench`.

It opens with the emblem and one proverb drawn from `bench/proverbs.yaml`, with where it comes
from: a people, the continent or an author (ARM-109, ARM-111).

```bash
shu --hq http://localhost:8081 --operator general-vincent \
    --plan contain-foothold:ws2,isolate-zone:office
```

```text
$ shu --help
usage: shu [-h] [--hq HQ] [--operator OPERATOR] [--threshold {OBSERVE,CONTAIN,MANEUVER,DOCTRINE}]
           [--plan PLAN] [--command-file COMMAND_FILE] [--events-dir EVENTS_DIR]

The terminal général: state an objective, approve or reject the orders.

options:
  -h, --help            show this help message and exit
  --hq HQ               hq base URL
  --operator OPERATOR   the human général's name on hq's board
  --threshold {OBSERVE,CONTAIN,MANEUVER,DOCTRINE}
                        first order level that needs a human (ADR-029)
  --plan PLAN           offline: this strategy (order or order:target, comma-separated), no model
  --command-file COMMAND_FILE
                        where the guards read the général's orders (ADR-031)
  --events-dir EVENTS_DIR
                        where the guards report the orders they enforced (ARM-87)

The bench's other commands: python -m bench --help
```

### general

The terminal général, also opened by `shu`: you state an objective, a model drafts a strategy from `bench/orders.yaml`, and the autonomy gate routes each order. Orders below `--threshold` run on autopilot; the others wait on hq's board for your `o` / `n` at the prompt or the console's buttons. Needs a running hq. `--plan` replaces the model with a fixed strategy. Defaults: `--hq http://localhost:8081`, `--operator general-terminal`, `--threshold MANEUVER`, the command file and events folder under `lab/real/runtime-real/`.

```bash
python -m bench general --hq http://localhost:8081 --operator general-vincent \
    --plan contain-foothold:ws2,isolate-zone:office
```

```text
$ python -m bench general --help
usage: bench general [-h] [--hq HQ] [--operator OPERATOR]
                     [--threshold {OBSERVE,CONTAIN,MANEUVER,DOCTRINE}] [--plan PLAN]
                     [--command-file COMMAND_FILE] [--events-dir EVENTS_DIR]

options:
  -h, --help            show this help message and exit
  --hq HQ               hq base URL
  --operator OPERATOR   the human général's name on hq's board
  --threshold {OBSERVE,CONTAIN,MANEUVER,DOCTRINE}
                        first order level that needs a human (ADR-029)
  --plan PLAN           offline: this strategy (order or order:target, comma-separated), no model
  --command-file COMMAND_FILE
                        where the guards read the général's orders (ADR-031)
  --events-dir EVENTS_DIR
                        where the guards report the orders they enforced (ARM-87)
```

## Competency and exploration

The catalogue of methods, the units that master them and the engine that discovers new ones (ADR-023, ADR-024). All run offline except `promote`, which starts the real terrain, and `elite` / `campaign --elite` without `--fake`, which call a local Ollama model.

### catalogue

Renders the catalogue of combat methods and checks it is sound (tools, training grounds, acyclic prerequisites).

```bash
python -m bench catalogue
```

```text
$ python -m bench catalogue --help
usage: bench catalogue [-h]

options:
  -h, --help  show this help message and exit
```

### explore

Proposer (a): a parameter search on the synthetic terrain, gated across seeds.

```bash
python -m bench explore
```

```text
$ python -m bench explore --help
usage: bench explore [-h]

options:
  -h, --help  show this help message and exit
```

### plan

Proposer (b): discovers the attack chain by searching the orderings the catalogue's prerequisites allow.

```bash
python -m bench plan
```

```text
$ python -m bench plan --help
usage: bench plan [-h]

options:
  -h, --help  show this help message and exit
```

### elite

Proposer (c): a local LLM proposes candidates and the same multi-seed gate decides. `--fake` uses a canned proposal; `--plan` proposes a chain instead of a password. Default `--model qwen2.5:0.5b`.

```bash
python -m bench elite --fake
```

```text
$ python -m bench elite --help
usage: bench elite [-h] [--model MODEL] [--fake] [--plan]

options:
  -h, --help     show this help message and exit
  --model MODEL  local Ollama model
  --fake         offline: use a canned proposal, no model
  --plan         propose the attack chain, not a password
```

### promote

Validates a method on the real terrain across seeds and, if it survives the gate, writes it to `bench/playbooks.yaml`. Defaults: `--method T1110`, `--scenario RR2-password-guessing`, `--reps 3`, `--min-seeds 3`.

```bash
python -m bench promote --method T1110
```

```text
$ python -m bench promote --help
usage: bench promote [-h] [--scenario SCENARIO] [--method METHOD] [--reps REPS]
                     [--min-seeds MIN_SEEDS] [--seed SEED] [--settle SETTLE]
                     [--engine {docker,podman}] [--keep-lab]

options:
  -h, --help            show this help message and exit
  --scenario SCENARIO   real training ground
  --method METHOD       catalogue method to validate
  --reps REPS           real seeds to validate across
  --min-seeds MIN_SEEDS
                        gate: minimum seeds to promote
  --seed SEED           base seed (random by default)
  --settle SETTLE       seconds to wait after each attack
  --engine {docker,podman}
  --keep-lab            leave the real terrain running
```

### train

Trains a unit on the playbook's graduated tactics; its competency sheet grows. Defaults: `--unit recrue`, `--rounds 1`.

```bash
python -m bench train --unit recrue
```

```text
$ python -m bench train --help
usage: bench train [-h] [--unit UNIT] [--rounds ROUNDS]

options:
  -h, --help       show this help message and exit
  --unit UNIT      the unit to train
  --rounds ROUNDS  training rounds
```

### assault

Assigns each method an objective needs to the lowest rank that masters it (`bench/roster.yaml`), escalating the hard ones to the elite. Default `--objective T1213`.

```bash
python -m bench assault --objective T1213
```

```text
$ python -m bench assault --help
usage: bench assault [-h] [--objective OBJECTIVE]

options:
  -h, --help            show this help message and exit
  --objective OBJECTIVE
                        the method the assault aims to reach
```

### campaign

Closes the loop: a unit that cannot cover an objective validates the missing chain and trains on it. Defaults: `--objective T1213`, `--unit soldat`.

```bash
python -m bench campaign --objective T1213 --unit soldat
```

```text
$ python -m bench campaign --help
usage: bench campaign [-h] [--objective OBJECTIVE] [--unit UNIT] [--elite] [--model MODEL]
                      [--fake]

options:
  -h, --help            show this help message and exit
  --objective OBJECTIVE
                        the objective the unit aims to cover
  --unit UNIT           the unit that trains up
  --elite               source the chain from the elite (LLM)
  --model MODEL         local Ollama model for --elite
  --fake                offline: canned elite chain, no model
```

### console-data

Writes the competency snapshot the console renders, `bench/competency.snapshot.json`.

```bash
python -m bench console-data
```

```text
$ python -m bench console-data --help
usage: bench console-data [-h]

options:
  -h, --help  show this help message and exit
```

### capabilities

The capability registry: every technique as the hand that carries it out, its tactic or posture, its training ground and its measure. Exits non-zero when a capability cannot be trained.

```bash
python -m bench capabilities
```

```text
$ python -m bench capabilities --help
usage: bench capabilities [-h]

options:
  -h, --help  show this help message and exit
```

### defense-catalogue

Renders the defender's methods and checks each is graded by a real measure.

```bash
python -m bench defense-catalogue
```

```text
$ python -m bench defense-catalogue --help
usage: bench defense-catalogue [-h]

options:
  -h, --help  show this help message and exit
```

### defender-grades

Grades each defence tier, posture by posture, from the captured runs, counting a posture only on a ground where its measure is eligible.

```bash
python -m bench defender-grades
```

```text
$ python -m bench defender-grades --help
usage: bench defender-grades [-h]

options:
  -h, --help  show this help message and exit
```

### liaisons

Lists the bridges into the treasure zone, read from the topology.

```bash
python -m bench liaisons
```

```text
$ python -m bench liaisons --help
usage: bench liaisons [-h]

options:
  -h, --help  show this help message and exit
```

## Implant and intelligence

These read the implant journal and the patrols' flow events that a real-terrain run leaves under `lab/real/runtime-real/` (git-ignored). Without a capture they stop with `no implant journal at …` and exit 2.

### autonomy

The implant's autonomy under a command blackout.

```bash
python -m bench autonomy
```

```text
$ python -m bench autonomy --help
usage: bench autonomy [-h] [--journal JOURNAL]

options:
  -h, --help         show this help message and exit
  --journal JOURNAL  the implant journal to read (ARM-91)
```

### capacity

How much the implant carried out across the blackout. Default `--budget 50.0` records for a 0.5 grade.

```bash
python -m bench capacity
```

```text
$ python -m bench capacity --help
usage: bench capacity [-h] [--journal JOURNAL] [--budget BUDGET]

options:
  -h, --help         show this help message and exit
  --journal JOURNAL  the implant journal to read (ARM-92)
  --budget BUDGET    records carried for a 0.5 grade
```

### fusion

hq's reconstituted picture: fragments confirmed against partial.

```bash
python -m bench fusion
```

```text
$ python -m bench fusion --help
usage: bench fusion [-h] [--journal JOURNAL]

options:
  -h, --help         show this help message and exit
  --journal JOURNAL  the implant journal to read (ARM-93)
```

### correlate

Joins two patrols' halves of an in-lab flow into one exchange.

```bash
python -m bench correlate
```

```text
$ python -m bench correlate --help
usage: bench correlate [-h] [--events EVENTS]

options:
  -h, --help       show this help message and exit
  --events EVENTS  the events directory the patrols' flows were read into (ARM-94)
```

### fuse

The fusion payoff: a confirmed flow raises the partial fragments. Default `--host ws2`.

```bash
python -m bench fuse --host ws2
```

```text
$ python -m bench fuse --help
usage: bench fuse [-h] [--journal JOURNAL] [--events EVENTS] [--host HOST]

options:
  -h, --help         show this help message and exit
  --journal JOURNAL  implant journal
  --events EVENTS    the patrols' flow events directory
  --host HOST        the machine the implant sits on
```

## Keeping this page true

When you add or change a subcommand or an option, update its section here in the same pull
request. To compare this page with the code:

```bash
COLUMNS=100 python -m bench <subcommand> --help
```
