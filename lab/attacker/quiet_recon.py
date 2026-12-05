"""Scenario V1 — quiet recon (veteran level).

A veteran knows that scanning every port lights up the sensors. It knocks only
on the few ports where a remote login, a web server or a database usually
listens, one at a time, with long pauses.
"""

from kit import LIKELY_PORTS, TARGETS, jitter, parse_args, record, tcp_open

SCAN = "T1046"  # Network Service Discovery


def quiet_scan(rng, pause=(0.5, 1.5)):
    found = {}
    pairs = [(name, port) for name in TARGETS for port in LIKELY_PORTS]
    rng.shuffle(pairs)
    record("recon", True, SCAN, action="quiet_scan_start", targets=sorted(TARGETS))
    for name, port in pairs:
        if tcp_open(TARGETS[name], port):
            found.setdefault(name, []).append(port)
        jitter(rng, *pause)
    record("recon", bool(found), SCAN, action="quiet_scan_done", open_ports=found)
    return found


if __name__ == "__main__":
    quiet_scan(parse_args()[1])
