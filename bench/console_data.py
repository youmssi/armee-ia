"""The console's competency snapshot: catalogue, playbook, roster and a sample assault, as one JSON
the web console reads (ARM-29). The single source stays the YAMLs and the Python compute here; the
committed snapshot is the generated artifact, guarded by a test so it cannot drift — the same
discipline as the lab's topology.json.
"""

import json

from bench.catalogue import CATALOGUE_PATH, load_catalogue
from bench.defense import load_defense_catalogue, load_scenario_measures, tier_competency
from bench.escalation import assault, load_roster
from bench.explore import required_methods
from bench.promote import read_playbook

HERE = CATALOGUE_PATH.parent
PLAYBOOK_PATH = HERE / "playbooks.yaml"
ROSTER_PATH = HERE / "roster.yaml"
SNAPSHOT_PATH = HERE / "competency.snapshot.json"
EPISODES_DIR = HERE.parent / "episodes"


def _load_episode_measures(episodes_dir=EPISODES_DIR):
    """The captured runs as (defense, scenario, measures), for grading the defender tiers."""
    episodes = []
    if episodes_dir.exists():
        for path in sorted(episodes_dir.glob("*.json")):
            ep = json.loads(path.read_text(encoding="utf-8"))
            episodes.append(
                {
                    "defense": ep["defense"],
                    "scenario": ep["scenario"],
                    "measures": ep.get("measures", {}),
                }
            )
    return episodes


def build_snapshot(*, objective="T1213"):
    """The whole competency state the console renders, computed from the doctrine files."""
    cat = load_catalogue()
    names = {m["id"]: m["name"] for m in cat.methods()}
    roster = load_roster(ROSTER_PATH)
    defense = load_defense_catalogue()

    catalogue = [
        {
            "id": m["id"],
            "name": m["name"],
            "tactic": m["tactic"],
            "layer": m["layer"],
            "tools": m["tools"],
            "requires": m["requires"],
            "trainingGround": m["training_ground"],
        }
        for m in cat.methods()
    ]

    required = sorted(required_methods(cat, objective))
    result = assault(required, roster)
    escalated = dict(result["escalations"])
    steps = [
        {
            "method": method,
            "name": names.get(method, ""),
            "rank": result["assignments"][method] or "—",
            "escalated": method in escalated,
        }
        for method in required
    ]

    return {
        "catalogue": catalogue,
        "playbook": read_playbook(PLAYBOOK_PATH),
        "roster": [{"rank": u.unit, "masters": sorted(u.mastered())} for u in roster],
        "assault": {
            "objective": objective,
            "objectiveName": names.get(objective, ""),
            "covered": result["covered"],
            "steps": steps,
        },
        "defense": [
            {
                "id": m["id"],
                "name": m["name"],
                "posture": m["posture"],
                "layer": m["layer"],
                "measure": m["measure"],
                "doctrine": m["doctrine"],
            }
            for m in defense.methods()
        ],
        "defenseGrades": _defender_grades(defense),
    }


def _defender_grades(defense):
    """Each defense tier's demonstrated proficiency per posture, from the captured runs, counting a
    posture only where its measure was eligible for the scenario (ARM-32)."""
    grades = tier_competency(_load_episode_measures(), defense, load_scenario_measures())
    return [
        {"tier": tier, "scores": {mid: round(v, 3) for mid, v in sorted(scores.items())}}
        for tier, scores in sorted(grades.items())
    ]


def render_snapshot():
    """The snapshot as the committed JSON text (sorted keys, trailing newline)."""
    return json.dumps(build_snapshot(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"
