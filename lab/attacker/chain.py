"""An adaptive adversary: strategies tried simplest-first, each giving way to the next
when it fails (vision §3, ADR-027).

The engine is pure and knows nothing of the lab: a strategy is just a named attempt that
returns a truthy result on success or a falsy one on failure. So it composes the existing
attack scripts by reusing them, and it records nothing itself — each strategy logs its own
ground truth, so the hand-off reads straight from the timeline (a failed initial_access by
one technique, then a successful one by the next).
"""

from collections import namedtuple


class Failure:
    """A strategy's failure, carrying the reason it failed — the "message d'erreur" the next
    strategy branches on (vision §3). Falsy, so a strategy may still simply return None when
    the reason does not matter."""

    __slots__ = ("reason",)

    def __init__(self, reason=None):
        self.reason = reason

    def __bool__(self):
        return False

    def __repr__(self):
        return f"Failure({self.reason!r})"


# name: how the trace refers to the strategy; technique: its MITRE id (documentation, so a
# reader sees the escalation simple -> complex); attempt: callable(context) -> result on
# success, else Failure(reason) or None; when: optional callable(last_reason) -> bool, the
# guard that decides whether this strategy applies given how the previous one failed.
Strategy = namedtuple("Strategy", "name technique attempt when")
Strategy.__new__.__defaults__ = (None,)  # `when` defaults to "always applicable"


def run_chain(strategies, context):
    """Try the applicable strategies in order; stop at the first that returns a truthy result.

    A strategy that fails returns `Failure(reason)` (or None). The next strategy's `when`
    guard, if any, is passed that reason and may decline — so the chain reacts to *how* the
    previous approach failed, not merely that it did (vision §3).

    Returns (winner, result, trace): `winner` is the successful strategy's name (or None if
    none succeeded), `result` is what it returned, and `trace` lists each
    (name, "success" | "failed" | "skipped") in order — so the escalation is explicit and
    testable.
    """
    trace = []
    last_reason = None
    for strategy in strategies:
        if strategy.when is not None and not strategy.when(last_reason):
            trace.append((strategy.name, "skipped"))
            continue
        result = strategy.attempt(context)
        if result:
            trace.append((strategy.name, "success"))
            return strategy.name, result, trace
        last_reason = getattr(result, "reason", None)
        trace.append((strategy.name, "failed"))
    return None, None, trace
