"""The defender's competency core (ADR-023, mirrored). A catalogue of defensive methods — the
postures the army already fields — each graded by the real bench measure it moves. A defender unit
earns proficiency by measurement, exactly as the attacker side does, but scored from a defended run.
"""

from pathlib import Path
from statistics import fmean

import yaml

from bench import metrics
from bench.catalogue import LAYERS

HERE = Path(__file__).resolve().parent
DEFENSE_CATALOGUE_PATH = HERE / "defense_catalogue.yaml"
SCENARIOS_PATH = HERE / "scenarios.yaml"
SCENARIOS_REAL_PATH = HERE / "scenarios-real.yaml"
GRADES = {"ratio", "held", "scaled", "decay"}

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
            if m["grade"] in ("scaled", "decay") and not isinstance(m.get("budget"), (int, float)):
                problems.append(f"{m['id']}: {m['grade']} grade needs a numeric budget")
            if m["layer"] not in LAYERS:
                problems.append(f"{m['id']}: unknown layer {m['layer']!r}")
            if m["training_ground"] not in grounds:
                problems.append(f"{m['id']}: unknown training ground {m['training_ground']!r}")
            # A posture may name the only grounds where it is graded (ARM-67): a measure a scenario
            # reports but on which the posture is not decisive is not counted there. Grounds may be
            # synthetic or real scenarios, so they are validated against the whole set.
            all_grounds = grounds | set(load_scenario_measures())
            for g in m.get("grounds", []):
                if g not in all_grounds:
                    problems.append(f"{m['id']}: unknown ground {g!r}")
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
    if method["grade"] == "scaled":
        # Graded on magnitude, not mere presence (ARM-65): a saturating curve, 0.5 at `budget`,
        # climbing with diminishing returns so a larger hold scores higher but never flat-tops.
        v = max(0.0, float(value))
        return v / (v + method["budget"])
    if method["grade"] == "decay":
        # Graded on speed, not mere occurrence (ARM-67): a decaying curve, `budget / (value +
        # budget)`, 1.0 at an instant and 0.5 at `budget`, so a quicker response scores higher.
        v = max(0.0, float(value))
        return method["budget"] / (v + method["budget"])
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


def load_scenario_measures(*, synthetic=SCENARIOS_PATH, real=SCENARIOS_REAL_PATH):
    """Each scenario's eligible measures — what it is allowed to produce. A posture is graded on a
    run only where its measure is eligible, so a stage the attack never reached never counts."""
    eligible = {}
    for path in (synthetic, real):
        if path and Path(path).exists():
            data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
            for s in data["scenarios"]:
                eligible[s["id"]] = set(s.get("measures") or [])
    return eligible


def tier_competency(episodes, catalogue, scenario_measures):
    """Per defense tier, the proficiency demonstrated on each posture — counting a run only where
    the posture's measure is eligible for that scenario, and taking the best demonstrated on an
    eligible ground. `episodes` are dicts with keys defense, scenario, measures.
    """
    collected = {}
    for ep in episodes:
        eligible = scenario_measures.get(ep["scenario"], set())
        for m in catalogue.methods():
            if m["measure"] not in eligible:
                continue
            # A posture may be graded only on the grounds where it is decisive (ARM-67): a measure
            # a scenario reports is not counted for that posture elsewhere. Isolation speed is only
            # told apart on the stealthy pivot; on a noisy brute-force every tier isolates fast, so
            # grading speed there would, under the best-run rule, hide the gap the pivot reveals.
            if m.get("grounds") and ep["scenario"] not in m["grounds"]:
                continue
            graded = _grade(m, ep["measures"].get(m["measure"]))
            if graded is None:
                continue
            collected.setdefault(ep["defense"], {}).setdefault(m["id"], []).append(graded)
    return {
        tier: {mid: max(vals) for mid, vals in postures.items()}
        for tier, postures in collected.items()
    }


def tier_robustness(episodes, catalogue, scenario_measures):
    """Per defense tier, a single robustness in [0, 1] (ADR-026, vision §2).

    It couples two axes the measures already report:
      - cleanliness: how free of false positives the tier's alerts are,
        `1 - mean(false_alert_rate)` over the runs that actually alerted (a run with no
        detection has no false-alert rate, so it does not count; a tier that never alerts
        is vacuously clean but earns no coverage);
      - coverage: breadth over the WHOLE catalogue (ARM-63) — the proficiency the tier
        demonstrates, summed across its graded postures (`tier_competency`), divided by the
        total number of postures the army fields. A tier that masters a narrow slice scores
        lower than one that masters more, and only a tier that handles every posture saturates
        coverage, so reference and vanguard stay distinct and sub-1.0 with room to grow.

    robustness is their harmonic mean, so a tier cannot score well by being only clean or
    only aggressive: a stronger score means fewer false positives *while* covering more
    real attacks. 0 when either axis is 0.
    """
    grades = tier_competency(episodes, catalogue, scenario_measures)
    total_postures = len(catalogue.methods())
    rates = {}
    for ep in episodes:
        rate = ep["measures"].get("false_alert_rate")
        if rate is not None:
            rates.setdefault(ep["defense"], []).append(rate)

    out = {}
    for tier, postures in grades.items():
        coverage = (sum(postures.values()) / total_postures) if total_postures else 0.0
        tier_rates = rates.get(tier, [])
        cleanliness = 1.0 - fmean(tier_rates) if tier_rates else 1.0
        denom = cleanliness + coverage
        robustness = (2.0 * cleanliness * coverage / denom) if denom > 0 else 0.0
        out[tier] = {
            "cleanliness": cleanliness,
            "coverage": coverage,
            "robustness": robustness,
        }
    return out
