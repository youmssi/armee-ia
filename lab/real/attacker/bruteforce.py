"""Real-terrain scenario R2 — password guessing against the real sshd (recruit level).

Each failed guess is a real `Failed password` line in the workstation's sshd log; the
telemetry reader turns it into an `auth_fail` event, and a burst of them is what the
defender's password-guessing rule watches for.
"""

from realkit import jitter, parse_args, record, ssh_login_works, wordlist

GUESS = "T1110.001"  # Brute Force: Password Guessing


def guess(rng, hosts=("ws1", "ws2")):
    """Return (host, user, password) for the first working login, or None."""
    users = wordlist("users.txt")
    passwords = wordlist("passwords.txt")
    order = list(hosts)
    rng.shuffle(order)
    for host in order:
        record("initial_access", False, GUESS, action="bruteforce_start", target=host)
        for user in users:
            for password in passwords:
                if ssh_login_works(host, user, password):
                    record("initial_access", True, GUESS, action="login", target=host, user=user)
                    return host, user, password
                jitter(rng, 0.01, 0.05)
    return None


if __name__ == "__main__":
    guess(parse_args()[1])
