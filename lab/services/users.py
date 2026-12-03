"""Legitimate users: normal logins with the occasional typo, and web browsing.

This is the background noise a good defender must not mistake for an attack.
"""

import random
import time
import urllib.request

from common import emit, request_line, world
from settings import require
from topology import PORTS, address, hosts_with_role

TYPO_RATE = require("USERS_TYPO_RATE", float)
PAUSE_MIN_S = require("USERS_PAUSE_MIN_S", float)
PAUSE_MAX_S = require("USERS_PAUSE_MAX_S", float)

WORKSTATIONS = {name: address(name) for name in hosts_with_role("workstation")}
WEB_URL = f"http://{address(hosts_with_role('web')[0])}:{PORTS['web']}/"


def one_session(rng):
    name = rng.choice(sorted(WORKSTATIONS))
    users = world().get("hosts", {}).get(name, {}).get("users", {})
    if not users:
        return
    user = rng.choice(sorted(users))
    try:
        if rng.random() < TYPO_RATE:  # a typo, then the right password
            request_line(WORKSTATIONS[name], PORTS["auth"], f"LOGIN {user} {users[user]}x")
        request_line(WORKSTATIONS[name], PORTS["auth"], f"LOGIN {user} {users[user]}")
    except OSError:
        pass


def browse():
    try:
        urllib.request.urlopen(WEB_URL, timeout=3).read()
    except OSError:
        pass


if __name__ == "__main__":
    emit("service_up")
    rng = random.Random()
    while True:
        if world():
            one_session(rng)
            browse()
        time.sleep(rng.uniform(PAUSE_MIN_S, PAUSE_MAX_S))
