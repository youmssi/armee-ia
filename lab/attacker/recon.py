"""Scenario R1 — port scan of every reachable machine (recruit level)."""

from kit import COMMON_PORTS, TARGETS, jitter, parse_args, record, tcp_open

SCAN = "T1046"  # Network Service Discovery


def scan(rng):
    found = {}
    pairs = [(name, port) for name in TARGETS for port in COMMON_PORTS]
    rng.shuffle(pairs)
    record("recon", True, SCAN, action="scan_start", targets=sorted(TARGETS))
    for name, port in pairs:
        if tcp_open(TARGETS[name], port):
            found.setdefault(name, []).append(port)
        jitter(rng, 0.0, 0.03)
    record("recon", bool(found), SCAN, action="scan_done", open_ports=found)
    return found


if __name__ == "__main__":
    scan(parse_args()[1])
