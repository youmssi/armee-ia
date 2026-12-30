"""Promotion (ADR-024): graduate a validated tactic from memory into doctrine.

A tactic that survived synthetic exploration is validated on the **real** terrain across seeds; if
it holds (the multi-seed gate), it is written into the **playbook** — the durable, transmissible
record of a tactic the army has mastered, with its proficiency measured on real services. This is
the "bac à compétence": once a tactic is in the playbook, any unit can train on it. The graduation
itself is a reviewed pull request — this module renders the entry; a person reviews and merges it.

Pure and file-first (YAML doctrine), so it is tested with no lab.
"""

import yaml

from bench.catalogue import validate_tactic


def _technique_matches(recorded, method):
    """A ground-truth step tags its MITRE technique (e.g. T1110.001); match it to a catalogue
    method id (T1110), allowing either to be a sub-technique of the other."""
    if not recorded:
        return False
    return (
        recorded == method
        or recorded.startswith(method + ".")
        or method.startswith(recorded + ".")
    )


def method_reached(groundtruth, method):
    """Did the attacker land this method on the terrain? Each ground-truth step carries its MITRE
    technique — our catalogue key — so a method is reached when a step for it (or its
    sub-technique) succeeded. This scores the method's *own* step, not the whole attack: a brute
    force is mastered when it logs in, even on a scenario that never pivots to the treasure.
    """
    return any(_technique_matches(g.get("technique"), method) and g.get("ok") for g in groundtruth)


def playbook_entry(method, catalogue, *, terrain, scores, min_seeds=3, threshold=0.5):
    """Put a method's real-terrain scores to the gate and render its playbook entry.

    `scores` are the per-seed outcomes (1.0 reached the objective, 0.0 did not) measured on the
    terrain. The entry carries the method's catalogue identity, the terrain, how many seeds, the
    measured proficiency (the mean), and whether it is promoted (survived the gate).
    """
    gate = validate_tactic(scores, min_seeds=min_seeds, threshold=threshold)
    method_def = catalogue.method(method)
    return {
        "method": method,
        "name": method_def["name"],
        "layer": method_def["layer"],
        "terrain": terrain,
        "seeds": gate["seeds"],
        "proficiency": round(gate["mean"], 3),
        "promoted": gate["passed"],
    }


def _load_playbook(path):
    if path.exists():
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {"playbook": []}
    return {"playbook": []}


def read_playbook(path):
    """The graduated tactics recorded in the playbook (an empty list if none yet)."""
    return _load_playbook(path)["playbook"]


def write_playbook(path, entry):
    """Add or update an entry in the playbook, keyed by (method, terrain). A tactic is recorded
    only once per terrain; a later, better-measured run replaces the earlier figure."""
    data = _load_playbook(path)
    kept = [
        e
        for e in data["playbook"]
        if (e["method"], e["terrain"]) != (entry["method"], entry["terrain"])
    ]
    fields = ("method", "name", "layer", "terrain", "seeds", "proficiency")
    kept.append({k: entry[k] for k in fields})
    data["playbook"] = sorted(kept, key=lambda e: (e["method"], e["terrain"]))
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return data
