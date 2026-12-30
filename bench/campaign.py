"""Closing the loop (ADR-024, ADR-023): a unit that cannot mount an assault discovers and trains
the competencies it lacks, until it can.

An assault on an objective needs a chain of methods. A unit that does not master all of them has a
gap. Rather than only escalate (ARM-27), the unit can *acquire* the missing competencies: the
exploration engine validates the chain, and the unit trains on it until the gap is closed. This is
the self-improving army — discover, measure, learn — exactly the "new methods mastered over time".
Pure: the exploration terrain is the catalogue's own prerequisite structure.
"""

from bench.catalogue import validate_tactic
from bench.explore import explore_plans, plan_reaches, required_methods


def run_campaign(objective, unit, catalogue, *, threshold=0.7, plan=None):
    """Close `unit`'s gap for `objective`: find the methods it lacks, validate the chain, and train
    the unit on the validated chain. The chain comes from the exploration search by default
    (proposer b); pass `plan` to validate a chain the elite reasoned out (proposer c) through the
    same multi-seed gate instead of searching. Returns what was required, the gaps before, what was
    trained, the chain and where it came from, and whether the unit now covers the objective.
    """
    required = sorted(required_methods(catalogue, objective))
    gaps_before = [m for m in required if not unit.masters(m, threshold)]

    if plan is None:
        result = explore_plans(
            catalogue,
            objective,
            lambda p, seed: 1.0 if plan_reaches(catalogue, p, objective) else 0.0,
        )
        chain, promoted, mean, source = (
            result["best"],
            result["promoted"],
            result["validation"]["mean"],
            "search",
        )
    else:
        chain = [m for m in plan if m in set(required)]
        gate = validate_tactic([1.0 if plan_reaches(catalogue, chain, objective) else 0.0] * 3)
        promoted, mean, source = gate["passed"], gate["mean"], "elite"

    trained = []
    if promoted:
        for method in required:
            unit.train(method, mean)
            trained.append(method)

    gaps_after = [m for m in required if not unit.masters(m, threshold)]
    return {
        "required": required,
        "gaps_before": gaps_before,
        "promoted": promoted,
        "trained": trained,
        "chain": list(chain) if chain else [],
        "source": source,
        "gaps_after": gaps_after,
        "covered": not gaps_after,
    }
