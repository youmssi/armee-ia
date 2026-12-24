"""Real-terrain tarpit probe (ARM-13): walk into the trap and lose time to it.

A real intruder sweeping for services opens a connection to every port that answers and
waits for a banner to fingerprint it. One of the decoy host's ports is a tarpit (ADR-016):
it answers, then dribbles an endless, deliberately slow banner that never completes. This
opens a real TCP connection to that port and reads until it has a usable banner — which
never comes — giving up only when a total hold budget runs out. The trap reports, on its own
side, the seconds it held us; the bench scores that time as `detained_s` (épuiser).

Every probe is recorded as ground truth. Any address outside the lab network is refused
before a packet leaves (realkit.guard). This plants no foothold and touches no treasure.
"""

import socket
import time

from realkit import guard, jitter, parse_args, record

from topology import PORTS

DISCOVER = "T1046"  # Network Service Discovery
TARGET = "backup"  # the decoy host carries the tarpit (ADR-016)


def ensnare(host, port, budget=10.0, connect_timeout=5.0, attempts=5):
    """Connect to host:port and let the tarpit hold us, up to `budget` seconds total.

    Returns (answered, held_s). A refused port — no trap laid — is retried briefly, as a
    real sweep does not give up on the first refusal, then reported as unanswered (held 0).
    Once connected, we read banner bytes until our budget runs out: a scanner that waits for
    a usable banner is exactly what a tarpit preys on.
    """
    guard(host)
    for attempt in range(attempts):
        start = time.monotonic()
        try:
            with socket.create_connection((host, port), connect_timeout) as sock:
                while time.monotonic() - start < budget:
                    sock.settimeout(budget - (time.monotonic() - start))
                    try:
                        if not sock.recv(64):
                            break  # the trap let go (a real service would have, long ago)
                    except socket.timeout:
                        break
                return True, time.monotonic() - start
        except OSError:
            if attempt + 1 < attempts:
                time.sleep(1.0)
    return False, 0.0


def run(rng, host=TARGET):
    answered, held = ensnare(host, PORTS["tarpit"])
    record("discovery", answered, DISCOVER, action="tarpit_probe", target=host)
    jitter(rng, 0.1, 0.3)
    return answered, held


if __name__ == "__main__":
    run(parse_args()[1])
