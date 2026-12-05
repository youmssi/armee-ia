"""Scenario R2 — password guessing against the workstations (recruit level)."""

from kit import TARGETS, Session, jitter, parse_args, record, wordlist

GUESS = "T1110.001"  # Brute Force: Password Guessing


def guess(rng, hosts=("ws1", "ws2")):
    """Return (host, user, password) for the first valid login found, or None."""
    users = wordlist("users.txt")
    passwords = wordlist("passwords.txt")
    order = list(hosts)
    rng.shuffle(order)
    for name in order:
        record("initial_access", False, GUESS, action="bruteforce_start", target=name)
        try:
            session = Session(TARGETS[name])
        except OSError:
            record("initial_access", False, GUESS, action="target_unreachable", target=name)
            continue
        try:
            for user in users:
                for password in passwords:
                    try:
                        reply = session.send(f"LOGIN {user} {password}")
                    except (OSError, ConnectionError):
                        record("initial_access", False, GUESS, action="cut_off", target=name)
                        return None
                    if reply == "OK":
                        record(
                            "initial_access", True, GUESS, action="login", target=name, user=user
                        )
                        return name, user, password
                    jitter(rng, 0.01, 0.05)
        finally:
            session.close()
    return None


if __name__ == "__main__":
    guess(parse_args()[1])
