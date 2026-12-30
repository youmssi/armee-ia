"""Scenario R3b — an adaptive intrusion (vision §3, ADR-027).

Simplest first: guess a weak password (T1110.001, reusing R2). If no weak credential works,
escalate to the account we leaked — bought or phished (T1078, the veteran's move). Either
way, reuse the pivot's tail: loot the token and bounce to the treasure
(T1552.001 -> T1090.001 -> T1213). One approach gives way to the next; nothing already paid
for is thrown away.
"""

from chain import Failure, Strategy, run_chain
from valid_accounts import HUMAN_PAUSE, VALID

from bruteforce import guess_outcome
from kit import TARGETS, Session, jitter, parse_args, record
from pivot import loot_and_bounce

NO_PASSWORD = "no_weak_password"  # guessing failed: a host answered, no wordlist entry worked
UNREACHABLE = "unreachable"  # guessing failed differently: no host answered at all


class Context:
    """What the chain carries between strategies: the run's RNG, the leaked credentials
    (host, user, password) when the bench handed some over (else None), and the hosts to
    press. The adversary presses where it has a lead — the leaked account's host — so guessing
    is tried there first; with no lead it falls back to the workstations."""

    def __init__(self, rng, leak=None):
        self.rng = rng
        self.leak = leak
        self.hosts = (leak[0],) if leak else ("ws2", "ws1")


def _login(host, user, password):
    session = Session(TARGETS[host])
    ok = session.send(f"LOGIN {user} {password}") == "OK"
    return session, ok


def by_guessing(ctx):
    """Reuse R2: try the wordlists. Returns (host, session) on a hit, else a Failure whose
    reason tells the next strategy *why* — a wrong password (a host was there) or an
    unreachable terrain (no host answered), two failures that call for different next moves."""
    outcome = guess_outcome(ctx.rng, hosts=ctx.hosts)
    if outcome.found is None:
        return Failure(NO_PASSWORD if outcome.any_reachable else UNREACHABLE)
    host, user, password = outcome.found
    session, ok = _login(host, user, password)
    if not ok:
        session.close()
        return Failure(NO_PASSWORD)
    return host, session


def by_valid_account(ctx):
    """Escalate to the veteran's move: log in with the leaked credentials (T1078)."""
    if ctx.leak is None:
        return Failure("no_leak")
    host, user, password = ctx.leak
    jitter(ctx.rng, *HUMAN_PAUSE)
    session, ok = _login(host, user, password)
    record("initial_access", ok, VALID, action="login", target=host, user=user)
    if not ok:
        session.close()
        return Failure("bad_leak")
    return host, session


# The leaked account is the escalation *for a credential failure*: it applies only after
# guessing found no weak password (or as the opening move, when last_reason is None). When the
# terrain was unreachable (UNREACHABLE) the credentials were never the problem, so the chain
# does not waste the leak against a host that is not answering — it calls for a different
# branch (reach the host first), not for retrying credentials.
_AFTER_CREDENTIAL_FAILURE = {None, NO_PASSWORD}

STRATEGIES = [
    Strategy("guessing", "T1110.001", by_guessing),
    Strategy(
        "valid-account",
        "T1078",
        by_valid_account,
        when=lambda reason: reason in _AFTER_CREDENTIAL_FAILURE,
    ),
]


def intrude(rng, leak=None):
    """Run the chain; on a foothold, reuse loot_and_bounce to reach the treasure. True on
    success."""
    _, result, _ = run_chain(STRATEGIES, Context(rng, leak=leak))
    if not result:
        return False
    host, session = result
    try:
        return loot_and_bounce(rng, session, host)
    finally:
        session.close()


if __name__ == "__main__":
    args, rng = parse_args("--host", "--user", "--password")
    intrude(rng, leak=(args.host, args.user, args.password))
