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
from bench.score import compare, refused, render_report, score

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "lab"
RUNTIME = LAB / "runtime"
DOCTRINE = ROOT / "doctrine" / "principes.yaml"
SCENARIOS = ROOT / "bench" / "scenarios.yaml"
ENGINES = {"docker": ["docker", "compose"], "podman": ["podman", "compose"]}


def load_yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def env_file():
    """The settings file the lab runs with: .env when present, else .env.example."""
    local = ROOT / ".env"
    return local if local.exists() else ROOT / ".env.example"


def wordlist(name):
    lines = (LAB / "attacker" / name).read_text(encoding="utf-8").splitlines()
    return [w.strip() for w in lines if w.strip() and not w.startswith("#")]


# A bait account a password-guesser is sure to try (it leads the common list) but
# that no employee ever uses, and a bait file that dangles a fake token.
BAIT_USER = "admin"
BAIT_FILE = "backup_credentials.txt"


def make_world(seed):
    """Secrets for one run. ws2 always has one weak account and the db token lying around.

    Every workstation also carries decoys: a bait account, a bait file and the
    fake token the file reveals. Legitimate users never touch any of them, so a
    contact is near-certain to be an intruder.
    """
    rng = random.Random(seed)

    def hexstr(n):
        return "".join(rng.choice("abcdef0123456789") for _ in range(n))

    def strong():
        return "".join(rng.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(16))

    token = hexstr(24)
    decoy_token = hexstr(24)
    # The weak account is guessable but is never the bait name, so the two never clash.
    weak_user = rng.choice([u for u in wordlist("users.txt") if u != BAIT_USER])
    weak_password = rng.choice(wordlist("passwords.txt"))
    decoys = {
        "decoy_users": [BAIT_USER],
        "decoy_files": {BAIT_FILE: f"db token: {decoy_token}"},
    }
    return {
        "seed": seed,
        "hosts": {
            "ws1": {"users": {"alice": strong(), "carol": strong()}, "files": {}, **decoys},
            "ws2": {
                "users": {"dave": strong(), weak_user: weak_password},
                "files": {"notes.txt": f"db token: {token}"},
                **decoys,
            },
        },
        "db": {"token": token, "decoy_tokens": [decoy_token]},
        # What an attacker could buy or phish; only scenarios with `leak` receive it.
        "leaks": {"weak_account": {"host": "ws2", "user": weak_user, "password": weak_password}},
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


def one_run(lab, scenario, seed, defense, settle_s, model=None):
    world = reset_run(lab, seed, defense)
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
    time.sleep(settle_s)
    return metrics.compute(read_jsonl(RUNTIME / "events"), read_jsonl(RUNTIME / "groundtruth"))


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


def summarise(runs):
    isolations = [r["isolation_time_s"] for r in runs if r["isolation_time_s"] is not None]
    return {
        "runs": len(runs),
        "attacks_succeeded": int(sum(r["attack_succeeded"] for r in runs)),
        "mean_detections": statistics.fmean(r["detections"] for r in runs),
        "median_isolation_s": round(statistics.median(isolations), 3) if isolations else None,
    }


def cmd_run(args):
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


def cmd_compose(_args):
    print(f"Wrote {compose_file.write().relative_to(ROOT)}")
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


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bench")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="replay the scenarios in the lab")
    run.add_argument("--defense", choices=["none", "reference"], default="reference")
    run.add_argument("--engine", choices=sorted(ENGINES), default="docker")
    run.add_argument("--reps", type=int, default=30)
    run.add_argument("--label", required=True)
    run.add_argument("--scenario", action="append", help="only this scenario (repeatable)")
    run.add_argument("--seed", type=int, help="first seed (random by default)")
    run.add_argument("--settle", type=float, default=2.0, help="seconds to wait after the attack")
    run.add_argument("--baseline", help="results of the previous version")
    run.add_argument("--keep-lab", action="store_true", help="leave the lab running")
    run.add_argument("--release", action="store_true", help="include release-only (AI) scenarios")
    run.set_defaults(func=cmd_run)

    sc = sub.add_parser("score", help="re-score a results file")
    sc.add_argument("results")
    sc.add_argument("--baseline")
    sc.set_defaults(func=cmd_score)

    co = sub.add_parser("compose", help="regenerate lab/compose.yaml from the topology")
    co.set_defaults(func=cmd_compose)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
