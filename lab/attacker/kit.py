"""Attacker toolkit for the isolated lab (stdlib only).

Every step is recorded as ground truth in /groundtruth/attacker.jsonl so the bench
knows exactly what the attacker did and when. Defenders never see this file.

These scripts only target the lab's own simulated machines: any address outside
the lab network is refused before a packet leaves.
"""

import argparse
import json
import os
import random
import socket
import time

from topology import PORTS, address, hosts_with_role, in_lab

GROUNDTRUTH = "/groundtruth/attacker.jsonl"
HERE = os.path.dirname(os.path.abspath(__file__))

# What the attacker can reach from where it is plugged in, and the treasure behind them.
# It cannot tell a decoy host from a real one, so decoys are targets like any other.
TARGETS = {
    name: address(name)
    for name in hosts_with_role("web") + hosts_with_role("workstation") + hosts_with_role("decoy")
}
TREASURE = address(hosts_with_role("treasure")[0])
# The attacker's own guess at interesting ports, not the lab's real layout.
COMMON_PORTS = [21, 22, 23, 25, 80, 110, 139, 443, 445, 2222, 3306, 3389, 5432, 8080]
# The few ports a careful attacker tries first: remote login, web, database.
LIKELY_PORTS = [2222, 8080, 5432]


def guard(host):
    if not in_lab(host):
        raise SystemExit(f"refusing to touch {host}: outside the lab network")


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


def tcp_open(host, port, timeout=0.5):
    guard(host)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class Session:
    """A line-protocol session with a lab workstation."""

    def __init__(self, host, port=PORTS["auth"], timeout=3.0):
        guard(host)
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.fh = self.sock.makefile("rw", encoding="utf-8", newline="\n")
        self.fh.readline()  # banner

    def send(self, line):
        self.fh.write(line + "\n")
        self.fh.flush()
        reply = self.fh.readline()
        if not reply:
            raise ConnectionError("connection closed")
        return reply.strip()

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def parse_args(*extra):
    """Parse --seed plus any extra options; return (args, rng)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0)
    for name in extra:
        parser.add_argument(name, required=True)
    args = parser.parse_args()
    return args, random.Random(args.seed)


def jitter(rng, low=0.02, high=0.15):
    time.sleep(rng.uniform(low, high))
