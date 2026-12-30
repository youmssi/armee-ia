"""Closing the loop (ADR-024, ADR-023): a unit that cannot mount an assault discovers and trains
the competencies it lacks, until it can.

An assault on an objective needs a chain of methods. A unit that does not master all of them has a
gap. Rather than only escalate (ARM-27), the unit can *acquire* the missing competencies: the
exploration engine validates the chain, and the unit trains on it until the gap is closed. This is
the self-improving army — discover, measure, learn — exactly the "new methods mastered over time".
Pure: the exploration terrain is the catalogue's own prerequisite structure.
"""

from bench.explore import explore_plans, plan_reaches, required_methods


def run_campaign(objective, unit, catalogue, *, threshold=0.7):
    """Close `unit`'s gap for `objective`: find the methods it lacks, validate the chain by
    exploration (the multi-seed gate), and train the unit on the validated chain. Returns what was
    required, the gaps before, what was trained, and whether the unit now covers the objective.
    """
    required = sorted(required_methods(catalogue, objective))
    gaps_before = [m for m in required if not unit.masters(m, threshold)]

    result = explore_plans(
        catalogue,
        objective,
        lambda plan, seed: 1.0 if plan_reaches(catalogue, plan, objective) else 0.0,
    )

    trained = []
    if result["promoted"]:
        for method in required:
            unit.train(method, result["validation"]["mean"])
            trained.append(method)

    gaps_after = [m for m in required if not unit.masters(m, threshold)]
    return {
        "required": required,
        "gaps_before": gaps_before,
        "promoted": result["promoted"],
        "trained": trained,
        "gaps_after": gaps_after,
        "covered": not gaps_after,
    }
