"""Attacker toolkit for the real terrain (ARM-8, ADR-009).

The synthetic toolkit (lab/attacker/kit.py) speaks a line protocol to imitation
services. This one drives the real thing: it brute-forces a real OpenSSH server with
`sshpass`, logs in for real, reads the looted file over the real channel, and pivots
to the real PostgreSQL with a real `psql` run *from the foothold* — so the treasure
sees the connection arrive from the workstation, exactly as in a real intrusion.

Every step is still recorded as ground truth in /groundtruth/attacker.jsonl with its
MITRE ATT&CK technique, in the same shape the synthetic toolkit uses, so the bench's
metrics and scoreboard read it without change. The defender never sees this file.

Nothing here invents an exploit: it is ordinary ssh and psql against the lab's own
machines. Any address outside the lab network is refused before a packet leaves.
"""

import argparse
import json
import os
import random
import socket
import subprocess
import time

from topology import PORTS, in_lab

GROUNDTRUTH = "/groundtruth/attacker.jsonl"
HERE = os.path.dirname(os.path.abspath(__file__))

SSH_OPTS = [
    "-o", "StrictHostKeyChecking=no",
    "-o", "UserKnownHostsFile=/dev/null",
    "-o", "ConnectTimeout=5",
    "-o", "LogLevel=ERROR",
]  # fmt: skip


def guard(host):
    """Refuse any target outside the lab network, resolving a service name first."""
    try:
        ip = socket.gethostbyname(host)
    except OSError as exc:
        raise SystemExit(f"cannot resolve {host}: {exc}") from exc
    if not in_lab(ip):
        raise SystemExit(f"refusing to touch {host} ({ip}): outside the lab network")
    return ip


def record(phase, ok, technique, **fields):
    """Log one attacker step as ground truth, with its MITRE ATT&CK technique id."""
    entry = {
        "ts": time.time(),
        "type": "attack_step",
        "phase": phase,
        "ok": ok,
        "technique": technique,
        **fields,
    }
    with open(GROUNDTRUTH, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")


def wordlist(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return [w.strip() for w in fh if w.strip() and not w.startswith("#")]


def ssh(host, user, password, command, timeout=15):
    """Run `command` on `host` over real ssh as user/password. Return (ok, stdout)."""
    guard(host)
    proc = subprocess.run(
        ["sshpass", "-p", password, "ssh", *SSH_OPTS, "-p", str(PORTS["auth"]),
         f"{user}@{host}", command],
        capture_output=True, text=True, timeout=timeout,
    )  # fmt: skip
    return proc.returncode == 0, proc.stdout


def put(host, user, password, remote_path, content, timeout=15):
    """Write `content` to `remote_path` on `host` over real ssh — plant a file on the foothold."""
    guard(host)
    proc = subprocess.run(
        ["sshpass", "-p", password, "ssh", *SSH_OPTS, "-p", str(PORTS["auth"]),
         f"{user}@{host}", f"cat > {remote_path}"],
        input=content, capture_output=True, text=True, timeout=timeout,
    )  # fmt: skip
    return proc.returncode == 0


def launch(host, user, password, command, timeout=15):
    """Start `command` detached on `host` so it outlives this session (and a later quarantine)."""
    detached = f"nohup {command} >/dev/null 2>&1 & echo launched"
    ok, out = ssh(host, user, password, detached, timeout=timeout)
    return ok and "launched" in out


def ssh_login_works(host, user, password, timeout=15):
    """True when these credentials open a real shell (a `true` that exits 0)."""
    ok, _ = ssh(host, user, password, "true", timeout=timeout)
    return ok


def parse_args(*extra):
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0)
    for name in extra:
        parser.add_argument(name, required=True)
    args = parser.parse_args()
    return args, random.Random(args.seed)


def jitter(rng, low=0.02, high=0.15):
    time.sleep(rng.uniform(low, high))
