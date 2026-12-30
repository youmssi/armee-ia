"""Escalation (ADR-023): a unit attempts with the methods it masters, and calls the rank above —
up to the elite commando — for whatever it cannot cover.

The roster (`roster.yaml`) is the army's baseline competence by rank, lowest first. An assault needs
a set of methods; each is assigned to the *lowest* rank that masters it, so the elite is called only
for the hard parts. A method no rank masters is a gap — a new competency the army must train. Pure.
"""

import yaml

from bench.competency import CompetencySheet


def load_roster(path):
    """The roster as competency sheets, lowest rank first (its baseline methods at full mastery)."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [
        CompetencySheet(rank["rank"], {method: 1.0 for method in rank["masters"]})
        for rank in data["ranks"]
    ]


def assault(required, roster, *, threshold=0.7):
    """Assign each required method to the lowest-ranked unit that masters it.

    A method handled by a rank above the first one is an *escalation* (the soldier called for
    backup); a method no rank masters is *uncovered* (a gap to train). Returns the assignment, the
    escalations, the gaps, and whether the whole chain is covered.
    """
    assignments, escalations, uncovered = {}, [], []
    for method in required:
        unit = next((u for u in roster if u.masters(method, threshold)), None)
        assignments[method] = unit.unit if unit else None
        if unit is None:
            uncovered.append(method)
        elif unit is not roster[0]:
            escalations.append((method, unit.unit))
    return {
        "assignments": assignments,
        "escalations": escalations,
        "uncovered": uncovered,
        "covered": not uncovered,
    }
