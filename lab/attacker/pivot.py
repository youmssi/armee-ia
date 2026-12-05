"""Scenario R3 — full intrusion: scan, guess a password, loot a token, bounce to the treasure.

Kill chain: recon -> initial_access -> credential_access -> lateral_movement -> objective.
"""

from bruteforce import guess
from kit import TARGETS, TREASURE, Session, jitter, parse_args, record
from recon import scan
from topology import PORTS

LOOT = "T1552.001"  # Unsecured Credentials: Credentials In Files
BOUNCE = "T1090.001"  # Proxy: Internal Proxy (relay through the foothold)
COLLECT = "T1213"  # Data from Information Repositories


def loot_and_bounce(rng, session, foothold, pause=(0.2, 0.6)):
    """From a logged-in session, read the token and relay to the treasure. True on success."""
    notes = session.send("CAT notes.txt")
    token = notes.split("token:")[-1].strip() if "token:" in notes else None
    record("credential_access", token is not None, LOOT, action="loot", target=foothold)
    if token is None:
        return False
    jitter(rng, *pause)
    record("lateral_movement", False, BOUNCE, action="relay_attempt", via=foothold, target="db")
    reply = session.send(f"RELAY {TREASURE} {PORTS['db']} GET {token}")
    ok = reply.startswith("SECRET")
    record("lateral_movement", ok, BOUNCE, action="relay_result", via=foothold, target="db")
    record("objective", ok, COLLECT, action="exfiltrate", target="db")
    return ok


def intrude(rng):
    scan(rng)
    jitter(rng, 0.2, 0.6)
    foothold = guess(rng, hosts=("ws2", "ws1"))
    if foothold is None:
        return False
    name, user, password = foothold
    session = None
    try:
        session = Session(TARGETS[name])
        session.send(f"LOGIN {user} {password}")
        return loot_and_bounce(rng, session, name)
    except (OSError, ConnectionError):
        record("lateral_movement", False, BOUNCE, action="cut_off", via=name)
        return False
    finally:
        if session is not None:
            session.close()


if __name__ == "__main__":
    intrude(parse_args()[1])
