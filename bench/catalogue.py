"""The catalogue of combat methods and tools (ADR-023), and the exploration gate (ADR-024).

The catalogue is declarative doctrine (`catalogue.yaml`): the known methods, each keyed by its
MITRE ATT&CK id and enriched with our fields (layer, tactic, tools, observable, prerequisites,
training ground), and the tools that mirror the attacker toolkit. This module loads it, answers
questions about it, and checks its integrity against the scenarios and the toolkit.

`validate_tactic` is the gate a discovered tactic must pass before it is promoted into the
catalogue: reproducible across seeds, not a lucky single run. Pure, so it is tested without a lab.
"""

from pathlib import Path

import yaml

CATALOGUE_PATH = Path(__file__).resolve().parent / "catalogue.yaml"
LAYERS = {"network", "app", "db", "host"}

_WHITE, _GREY, _BLACK = 0, 1, 2  # DFS colours for cycle detection


class Catalogue:
    """The methods and tools of the catalogue, with the questions we ask of them."""

    def __init__(self, data):
        self._methods = {m["id"]: m for m in data.get("methods", [])}
        self._tools = {t["id"]: t for t in data.get("tools", [])}

    # -- access ---------------------------------------------------------------
    def methods(self):
        return list(self._methods.values())

    def method(self, method_id):
        return self._methods[method_id]

    def method_ids(self):
        return list(self._methods)

    def tools(self):
        return list(self._tools.values())

    def tool_ids(self):
        return set(self._tools)

    def by_layer(self, layer):
        return [m for m in self._methods.values() if m["layer"] == layer]

    def by_tactic(self, tactic):
        return [m for m in self._methods.values() if m["tactic"] == tactic]

    def requires(self, method_id):
        """The direct prerequisite method ids of a method."""
        return list(self._methods[method_id].get("requires", []))

    # -- integrity ------------------------------------------------------------
    def check_integrity(self, scenario_ids, tool_names):
        """Return a list of problems, empty when the catalogue is sound.

        A sound catalogue: every method's tools and prerequisites are known, its layer is one of
        ours, its training ground is a real scenario; the tools catalogue matches the toolkit
        exactly (no drift); and the prerequisite graph is acyclic.
        """
        problems = []
        scenario_ids = set(scenario_ids)

        if self.tool_ids() != set(tool_names):
            problems.append(
                f"tools catalogue {sorted(self.tool_ids())} != toolkit {sorted(tool_names)}"
            )

        for mid, method in self._methods.items():
            if method["layer"] not in LAYERS:
                problems.append(f"{mid}: layer {method['layer']!r} not in {sorted(LAYERS)}")
            for tool in method.get("tools", []):
                if tool not in self._tools:
                    problems.append(f"{mid}: unknown tool {tool!r}")
            for req in method.get("requires", []):
                if req not in self._methods:
                    problems.append(f"{mid}: unknown prerequisite {req!r}")
            ground = method.get("training_ground")
            if ground not in scenario_ids:
                problems.append(f"{mid}: training ground {ground!r} is not a scenario")

        problems.extend(self._cycle_problems())
        return problems

    def _cycle_problems(self):
        """Detect a cycle in the prerequisite graph (a method that needs itself, transitively)."""
        problems = []
        colour = dict.fromkeys(self._methods, _WHITE)

        def visit(mid, trail):
            colour[mid] = _GREY
            for req in self._methods[mid].get("requires", []):
                if req not in self._methods:
                    continue
                if colour[req] == _GREY:
                    problems.append(f"prerequisite cycle: {' -> '.join(trail + [req])}")
                elif colour[req] == _WHITE:
                    visit(req, trail + [req])
            colour[mid] = _BLACK

        for mid in self._methods:
            if colour[mid] == _WHITE:
                visit(mid, [mid])
        return problems


def load_catalogue(path=CATALOGUE_PATH):
    with open(path, encoding="utf-8") as fh:
        return Catalogue(yaml.safe_load(fh))


def validate_tactic(scores, *, min_seeds=3, threshold=0.5):
    """The exploration gate (ADR-024): is a discovered tactic worth promoting?

    A candidate is retained only if it is reproducible — run on at least `min_seeds` seeds, with a
    mean score at or above `threshold`. Exploration proposes; this measures and disposes. Pure.
    """
    seeds = len(scores)
    mean = sum(scores) / seeds if seeds else 0.0
    passed = seeds >= min_seeds and mean >= threshold
    return {"passed": passed, "seeds": seeds, "mean": mean}
