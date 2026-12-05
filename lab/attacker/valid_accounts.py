"""Scenario V2 — valid accounts (veteran level).

The veteran does not guess passwords: it bought or phished one. The bench hands
it the leaked credentials of the run. It logs in once, at a human pace, reads
the token left in a file and bounces to the treasure. No failed login, no bad
token, no scan: nothing a threshold rule can count.
"""

from kit import TARGETS, Session, jitter, parse_args, record
from pivot import BOUNCE, loot_and_bounce

VALID = "T1078"  # Valid Accounts
HUMAN_PAUSE = (1.0, 3.0)


def use_leak(rng, host, user, password):
    session = None
    try:
        jitter(rng, *HUMAN_PAUSE)
        session = Session(TARGETS[host])
        ok = session.send(f"LOGIN {user} {password}") == "OK"
        record("initial_access", ok, VALID, action="login", target=host, user=user)
        if not ok:
            return False
        jitter(rng, *HUMAN_PAUSE)
        return loot_and_bounce(rng, session, host, pause=HUMAN_PAUSE)
    except (OSError, ConnectionError):
        record("lateral_movement", False, BOUNCE, action="cut_off", via=host)
        return False
    finally:
        if session is not None:
            session.close()


if __name__ == "__main__":
    args, rng = parse_args("--host", "--user", "--password")
    use_leak(rng, args.host, args.user, args.password)
