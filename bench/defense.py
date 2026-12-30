"""The defender's competency core (ADR-023, mirrored). A catalogue of defensive methods — the
postures the army already fields — each graded by the real bench measure it moves. A defender unit
earns proficiency by measurement, exactly as the attacker side does, but scored from a defended run.
"""

from pathlib import Path

import yaml

from bench import metrics
from bench.catalogue import LAYERS

DEFENSE_CATALOGUE_PATH = Path(__file__).resolve().parent / "defense_catalogue.yaml"
SCENARIOS_PATH = Path(__file__).resolve().parent / "scenarios.yaml"
GRADES = {"ratio", "held"}

# The keys metrics.compute actually returns — the only measures a method may be graded by.
# A single ground-truth row (just a timestamp) is enough to make compute return its whole dict.
MEASURE_KEYS = set(metrics.compute([], [{"ts": 0.0}]))


def _scenario_ids(path=SCENARIOS_PATH):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return {s["id"] for s in data["scenarios"]}


class DefenseCatalogue:
    """The defensive methods and the measures that grade them."""

    def __init__(self, methods):
        self._methods = list(methods)
        self._by_id = {m["id"]: m for m in self._methods}

    def methods(self):
        return list(self._methods)

    def method(self, method_id):
        return self._by_id[method_id]

    def method_ids(self):
        return [m["id"] for m in self._methods]

    def by_layer(self, layer):
        return [m for m in self._methods if m["layer"] == layer]

    def check_integrity(self, *, scenarios=None):
        """Every method must be graded by a real measure on a real training ground. Returns the list
        of problems (empty when sound)."""
        grounds = scenarios if scenarios is not None else _scenario_ids()
        problems = []
        for m in self._methods:
            if m["measure"] not in MEASURE_KEYS:
                problems.append(f"{m['id']}: unknown measure {m['measure']!r}")
            if m["grade"] not in GRADES:
                problems.append(f"{m['id']}: unknown grade {m['grade']!r}")
            if m["layer"] not in LAYERS:
                problems.append(f"{m['id']}: unknown layer {m['layer']!r}")
            if m["training_ground"] not in grounds:
                problems.append(f"{m['id']}: unknown training ground {m['training_ground']!r}")
        return problems


def load_defense_catalogue(path=DEFENSE_CATALOGUE_PATH):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return DefenseCatalogue(data["methods"])


def _grade(method, value):
    """Map a raw measure value to a 0..1 proficiency per the method's grade."""
    if value is None:
        return None
    if method["grade"] == "held":
        return 1.0 if value > 0 else 0.0
    return max(0.0, min(1.0, float(value)))


def defender_competency(measures, catalogue):
    """The proficiency a defended run demonstrates on each defensive method, from its measures.
    A method whose measure the run did not record is left out (nothing to grade)."""
    scored = {}
    for m in catalogue.methods():
        graded = _grade(m, measures.get(m["measure"]))
        if graded is not None:
            scored[m["id"]] = graded
    return scored
