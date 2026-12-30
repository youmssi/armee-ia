"""An adaptive adversary: strategies tried simplest-first, each giving way to the next
when it fails (vision §3, ADR-027).

The engine is pure and knows nothing of the lab: a strategy is just a named attempt that
returns a truthy result on success or a falsy one on failure. So it composes the existing
attack scripts by reusing them, and it records nothing itself — each strategy logs its own
ground truth, so the hand-off reads straight from the timeline (a failed initial_access by
one technique, then a successful one by the next).
"""

from collections import namedtuple

# name: how the trace refers to the strategy; technique: its MITRE id (documentation, so a
# reader sees the escalation simple -> complex); attempt: callable(context) -> result|falsy.
Strategy = namedtuple("Strategy", "name technique attempt")


def run_chain(strategies, context):
    """Try each strategy in order; stop at the first that returns a truthy result.

    Returns (winner, result, trace): `winner` is the successful strategy's name (or None if
    all failed), `result` is what it returned, and `trace` is the list of
    (name, "success" | "failed") in the order tried — so the escalation from one approach to
    the next is explicit and testable.
    """
    trace = []
    for strategy in strategies:
        result = strategy.attempt(context)
        if result:
            trace.append((strategy.name, "success"))
            return strategy.name, result, trace
        trace.append((strategy.name, "failed"))
    return None, None, trace
