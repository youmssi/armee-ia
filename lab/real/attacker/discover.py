"""Real-terrain discovery sweep (ARM-12): enumerate the office hosts, trip the decoy.

A real intruder sweeps the local network for live services before committing to a foothold.
This opens a real TCP connection to each office workstation's ssh port and reads the banner
— ordinary service discovery, no login attempted. One of those hosts is a decoy no
legitimate user ever touches (topology role `decoy`); the probe that reaches it springs the
tripwire at the discovery step, before any foothold exists.

Every probe is recorded as ground truth. Any address outside the lab network is refused
before a packet leaves (realkit.guard). This sweep plants no foothold and touches no
treasure.
"""

import socket
import time

from realkit import guard, jitter, parse_args, record

from topology import PORTS

DISCOVER = "T1046"  # Network Service Discovery
OFFICE_HOSTS = ("ws1", "ws2", "backup")


def probe(host, port, timeout=5.0, attempts=5):
    """Open a real TCP connection to host:port and read its banner. True if it answered.

    A refused port is retried briefly: a real sweep does not give up on the first refusal,
    and a workstation's sshd may still be coming up early in a run.
    """
    guard(host)
    for attempt in range(attempts):
        try:
            with socket.create_connection((host, port), timeout) as sock:
                sock.settimeout(timeout)
                sock.recv(64)
            return True
        except OSError:
            if attempt + 1 < attempts:
                time.sleep(1.0)
    return False


def sweep(rng, hosts=OFFICE_HOSTS):
    """Probe each office host's ssh port in a shuffled order, recording every touch."""
    order = list(hosts)
    rng.shuffle(order)
    for host in order:
        answered = probe(host, PORTS["auth"])
        record("discovery", answered, DISCOVER, action="probe", target=host)
        jitter(rng, 0.1, 0.3)


if __name__ == "__main__":
    sweep(parse_args()[1])
