"""Legitimate users on the real terrain (ARM-14, ADR-017).

The synthetic lab has always run a benign-user emulator (lab/services/users.py); the real
terrain had none, so `false_alert_rate` there measured nothing — there was no real employee
a rule could wrongly isolate, and the measure was a vacuous zero. This is that employee, on
real services: it logs in to a real workstation over real ssh with a valid account read from
the run's world, now and then fumbling the password once first (the everyday "lost password"
slip), and browses the real web host. It is the background noise a good defender must never
mistake for an attack.

It writes no ground truth and no events. Its signal is the workstations' own sshd
"Accepted"/"Failed" lines and nginx's access log — which the telemetry reader already tails —
arriving from the users host's address, which is not the attacker's, so the metrics count any
decision against it as a false positive.

Like the attacker toolkit it refuses any target outside the lab network before a packet
leaves. Unlike it, it never touches the treasure, the decoy host or the bait accounts: a real
employee uses their own workstation and the intranet, nothing more.
"""

import json
import os
import random
import socket
import subprocess
import time
import urllib.request

from settings import require
from topology import PORTS, address, hosts_with_role, in_lab

WORLD = os.environ.get("WORLD_FILE", "/world/world.json")
TYPO_RATE = require("USERS_TYPO_RATE", float)
PAUSE_MIN_S = require("USERS_PAUSE_MIN_S", float)
PAUSE_MAX_S = require("USERS_PAUSE_MAX_S", float)

SSH_OPTS = [
    "-o", "StrictHostKeyChecking=no",
    "-o", "UserKnownHostsFile=/dev/null",
    "-o", "ConnectTimeout=5",
    "-o", "LogLevel=ERROR",
]  # fmt: skip

# The office workstations a real employee logs in to. The decoy host and the treasure are
# deliberately excluded: nothing legitimate ever touches them (ADR-015), so a contact there
# is a tripwire, not noise.
WORKSTATIONS = sorted(hosts_with_role("workstation"))
WEB_URL = f"http://{address(hosts_with_role('web')[0], 'dmz')}:80/"
BAIT_USER = "admin"  # the decoy account (run.make_world); a real employee never uses it
TREASURE = hosts_with_role("treasure")[0]  # the compose service name, resolved on the vault


def world():
    try:
        with open(WORLD, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def guard(host):
    """Refuse any target outside the lab network, resolving a service name first."""
    ip = socket.gethostbyname(host)
    if not in_lab(ip):
        raise SystemExit(f"refusing to touch {host} ({ip}): outside the lab network")


def ssh_login(host, user, password, command="true", timeout=15):
    """One real ssh login as user/password, running a harmless command. Return True on success."""
    guard(host)
    proc = subprocess.run(
        ["sshpass", "-p", password, "ssh", *SSH_OPTS, "-p", str(PORTS["auth"]),
         f"{user}@{host}", command],
        capture_output=True, text=True, timeout=timeout,
    )  # fmt: skip
    return proc.returncode == 0


def one_session(rng):
    """A single employee sitting down: maybe one password slip, then a clean login."""
    hosts = world().get("hosts", {})
    candidates = [h for h in WORKSTATIONS if hosts.get(h, {}).get("users")]
    if not candidates:
        return
    host = rng.choice(candidates)
    accounts = {u: p for u, p in hosts[host]["users"].items() if u != BAIT_USER}
    if not accounts:
        return
    user = rng.choice(sorted(accounts))
    password = accounts[user]
    try:
        if rng.random() < TYPO_RATE:
            # A single fumbled password — one real auth failure, far below the guessing
            # threshold — then the right one. This is what "lost password" looks like in a log.
            ssh_login(host, user, password + "x")
        ssh_login(host, user, password)
    except (OSError, subprocess.TimeoutExpired):
        pass  # sshd not up yet, or a slow login: try again next session


def browse():
    try:
        urllib.request.urlopen(WEB_URL, timeout=3).read()
    except OSError:
        pass


def query_db():
    """A legitimate, authenticated query against the real treasure — a DB admin on the office
    segment checking in (ARM-15, ADR-018). It reads the run's token and runs `select 1`; the
    connection authenticates at once, so it is normal business, never the hunt's probe, and
    the read comes from the users host — never a compromised foothold — so it does not touch
    the treasure's intactness.
    """
    token = world().get("db", {}).get("token")
    if not token:
        return
    try:
        guard(TREASURE)
    except SystemExit:
        return
    env = {**os.environ, "PGPASSWORD": token, "PGCONNECT_TIMEOUT": "5"}
    try:
        subprocess.run(
            ["psql", "-h", TREASURE, "-p", str(PORTS["db"]), "-U", "vault", "-d", "vault",
             "-w", "-c", "select 1"],
            capture_output=True, text=True, timeout=15, env=env,
        )  # fmt: skip
    except (OSError, subprocess.TimeoutExpired):
        pass


if __name__ == "__main__":
    rng = random.Random()
    while True:
        one_session(rng)
        browse()
        query_db()
        time.sleep(rng.uniform(PAUSE_MIN_S, PAUSE_MAX_S))
