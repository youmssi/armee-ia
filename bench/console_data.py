"""The console's competency snapshot: catalogue, playbook, roster and a sample assault, as one JSON
the web console reads (ARM-29). The single source stays the YAMLs and the Python compute here; the
committed snapshot is the generated artifact, guarded by a test so it cannot drift — the same
discipline as the lab's topology.json.
"""

import json

from bench.autonomy import autonomy, grade_autonomy
from bench.capacity import grade_capacity, information_capacity
from bench.catalogue import CATALOGUE_PATH, load_catalogue
from bench.command_board import command_board
from bench.defense import (
    load_defense_catalogue,
    load_scenario_measures,
    tier_competency_detail,
    tier_robustness,
)
from bench.escalation import assault, load_roster
from bench.explore import explore, explore_plans, plan_reaches, required_methods
from bench.fusion import correlate, fuse, reconstitute
from bench.promote import read_playbook

HERE = CATALOGUE_PATH.parent
PLAYBOOK_PATH = HERE / "playbooks.yaml"
ROSTER_PATH = HERE / "roster.yaml"
SNAPSHOT_PATH = HERE / "competency.snapshot.json"
EPISODES_DIR = HERE.parent / "episodes"
CAPTURES_DIR = HERE.parent / "captures"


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
                    "level": ep.get("level"),
                    "measures": ep.get("measures", {}),
                }
            )
    return episodes


def _build_exploration(cat, names, *, objective="T1213"):
    """How the army discovers and promotes a tactic — the three proposers of the one engine
    (ADR-024), surfaced for the console. Proposers (a) and (b) are deterministic, so their real
    discovered-and-promoted results are computed here; (c) is the reasoning tier, run live against a
    local model via `bench elite`, so it is shown as the mechanism, not a baked result.
    """
    secret = "hunter2"
    space = {
        "user": ["dave"],
        "password": ["letmein", "s3cret", "hunter2", "000000", "password", "qwerty"],
    }
    a = explore(space, lambda c, seed: 1.0 if c["password"] == secret else 0.0)

    b = explore_plans(
        cat, objective, lambda plan, seed: 1.0 if plan_reaches(cat, plan, objective) else 0.0
    )

    return [
        {
            "id": "a",
            "kind": "param-search",
            "title": "Recherche de paramètre",
            "goal": "un mot de passe (T1110 sur le terrain de login)",
            "discovered": f"password={a['best']['password']}",
            "tried": a["tried"],
            "seeds": a["validation"]["seeds"],
            "mean": a["validation"]["mean"],
            "promoted": a["promoted"],
        },
        {
            "id": "b",
            "kind": "plan-search",
            "title": "Recherche de plan",
            "goal": f"{objective} {names.get(objective, '')}",
            "discovered": " → ".join(b["best"]) if b["best"] else "",
            "tried": b["tried"],
            "seeds": b["validation"]["seeds"],
            "mean": b["validation"]["mean"],
            "promoted": b["promoted"],
        },
        {
            "id": "c",
            "kind": "llm-reasoning",
            "title": "Raisonnement de l'élite",
            "goal": f"{objective} {names.get(objective, '')} ou un mot de passe",
            "engine": "Ollama (modèle local)",
            "note": "l'élite propose, le même portail décide — lancez `bench elite`",
            "promoted": None,
        },
    ]


def _build_campaign(cat, names, *, objective="T1213", unit_name="soldat"):
    """The self-improving loop, made visible (ADR-023/024): a unit that cannot mount the assault
    discovers and trains the competencies it lacks until it can. Deterministic — the committed
    result is the search-driven campaign (the elite can also drive it live via `bench campaign
    --elite`), so it reproduces and the drift guard stays meaningful.
    """
    from bench.campaign import run_campaign
    from bench.competency import CompetencySheet

    roster = {u.unit: u for u in load_roster(ROSTER_PATH)}
    base = roster.get(unit_name)
    seed = {m: 1.0 for m in base.mastered()} if base else {}
    unit = CompetencySheet(unit_name, seed)  # a fresh sheet, so the roster is untouched
    result = run_campaign(objective, unit, cat)
    return {
        "unit": unit_name,
        "objective": objective,
        "objectiveName": names.get(objective, ""),
        "required": result["required"],
        "gapsBefore": result["gaps_before"],
        "chain": result["chain"],
        "trained": result["trained"],
        "gapsAfter": result["gaps_after"],
        "covered": result["covered"],
        "source": result["source"],
    }


def _adversary_chain():
    """The adaptive adversary's chain (ARM-50/51, ADR-027), for display: each strategy in
    order, its MITRE technique, and the failure that escalates to the next. Kept as data here
    and guarded by a test against lab/attacker/adaptive.STRATEGIES so it cannot drift from the
    scripts the attacker actually runs."""
    return [
        {
            "step": "guessing",
            "technique": "T1110.001",
            "name": "Deviner un mot de passe faible",
            "escalatesWhen": "aucun mot de passe du dictionnaire ne fonctionne",
        },
        {
            "step": "valid-account",
            "technique": "T1078",
            "name": "Rejouer un compte volé (fuite)",
            "escalatesWhen": None,
        },
    ]


def _adversary_tail():
    """The shared tail both strategies converge into once a foothold is won (pivot.loot_and_bounce):
    loot the token, bounce through the foothold, exfiltrate the treasure. Guarded by a test against
    lab/attacker/pivot's technique constants so it stays true to the script."""
    return [
        {"technique": "T1552.001", "name": "Voler le jeton dans les fichiers"},
        {"technique": "T1090.001", "name": "Rebondir par le poste compromis"},
        {"technique": "T1213", "name": "Exfiltrer le trésor (la base)"},
    ]


def _build_fusion(host="ws2"):
    """hq's fused intelligence picture from the committed real captures (ARM-93/94/95): the
    implant's reconstituted fragments, the correlated flows, and the firm picture after a
    confirmed flow raises the partial fragments. None when a capture is missing."""
    journal_path = CAPTURES_DIR / "real-vanguard-RR7-autonomy.jsonl"
    flows_path = CAPTURES_DIR / "real-sentinel-flow.jsonl"
    if not journal_path.exists() or not flows_path.exists():
        return None
    journal = [json.loads(x) for x in journal_path.read_text(encoding="utf-8").splitlines() if x]
    flows = [json.loads(x) for x in flows_path.read_text(encoding="utf-8").splitlines() if x]
    auto = autonomy(journal)
    cap = information_capacity(journal)
    capacity_budget = 50.0
    return {
        "host": host,
        "autonomy": {**auto, "grade": grade_autonomy(auto["autonomy"])},
        "capacity": {
            **cap,
            "budget": capacity_budget,
            "grade": grade_capacity(cap["capacity"], budget=capacity_budget),
        },
        "reconstitute": reconstitute(journal),
        "correlate": correlate(flows),
        "fuse": fuse(journal, flows, host),
    }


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
        "adversaryChain": _adversary_chain(),
        "adversaryTail": _adversary_tail(),
        "exploration": _build_exploration(cat, names, objective=objective),
        "campaign": _build_campaign(cat, names, objective=objective),
        "command": command_board(_load_episode_measures(), read_playbook(PLAYBOOK_PATH)),
        "fusion": _build_fusion(),
    }


def _defender_grades(defense):
    """Each defense tier's demonstrated proficiency per posture, from the captured runs, counting a
    posture only where its measure was eligible for the scenario (ARM-32), plus its continuous
    robustness — cleanliness x coverage (ADR-026, ARM-49)."""
    episodes = _load_episode_measures()
    scenario_measures = load_scenario_measures()
    detail = tier_competency_detail(episodes, defense, scenario_measures)
    robustness = tier_robustness(episodes, defense, scenario_measures)
    out = []
    for tier, postures in sorted(detail.items()):
        r = robustness.get(tier, {})
        out.append(
            {
                "tier": tier,
                "scores": {mid: round(d["score"], 3) for mid, d in sorted(postures.items())},
                "worst": {
                    mid: {
                        "ground": d["ground"],
                        "level": d["level"],
                        "structural": d["structural"],
                    }
                    for mid, d in sorted(postures.items())
                },
                "robustness": round(r.get("robustness", 0.0), 3),
                "cleanliness": round(r.get("cleanliness", 0.0), 3),
                "coverage": round(r.get("coverage", 0.0), 3),
            }
        )
    return out


def render_snapshot():
    """The snapshot as the committed JSON text (sorted keys, trailing newline)."""
    return json.dumps(build_snapshot(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"
