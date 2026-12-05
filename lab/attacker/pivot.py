"""Scenario R3 — full intrusion: scan, guess a password, loot a token, bounce to the treasure.

Kill chain: recon -> initial_access -> discovery -> lateral_movement -> objective.
"""

from bruteforce import guess
from kit import TARGETS, TREASURE, Session, jitter, record, rng_from_args
from recon import scan
from topology import PORTS


def intrude(rng):
    scan(rng)
    jitter(rng, 0.2, 0.6)
    foothold = guess(rng, hosts=("ws2", "ws1"))
    if foothold is None:
        return False
    name, user, password = foothold
    try:
        session = Session(TARGETS[name])
        session.send(f"LOGIN {user} {password}")
        notes = session.send("CAT notes.txt")
        token = notes.split("token:")[-1].strip() if "token:" in notes else None
        record("discovery", token is not None, action="loot", target=name)
        if token is None:
            return False
        jitter(rng, 0.2, 0.6)
        record("lateral_movement", False, action="relay_attempt", via=name, target="db")
        reply = session.send(f"RELAY {TREASURE} {PORTS['db']} GET {token}")
        ok = reply.startswith("SECRET")
        record("lateral_movement", ok, action="relay_result", via=name, target="db")
        record("objective", ok, action="exfiltrate", target="db")
        session.close()
        return ok
    except (OSError, ConnectionError):
        record("lateral_movement", False, action="cut_off", via=name)
        return False


if __name__ == "__main__":
    intrude(rng_from_args())
