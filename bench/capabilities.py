"""The capability registry (ARM-86, Arc C of ADR-028).

A capability is a technique the army has mastered, attack or defence, written as the same four
parts: the **hand** that carries it out (attack: the toolkit tools; defence: the agent), its
**posture** (defence) or **tactic** (attack), its **training ground** (the scenario a unit
replays to train it) and the **measure** that grades it there. The two catalogues stay the
source of truth (``catalogue.yaml``, ``defense_catalogue.yaml``); the registry reads both and
checks the whole:

- an attack capability's tools are tools of the catalogue (which the catalogue's own check keeps in
  step with the attacker toolkit), and its ground is a scenario;
- a defence capability's agent is one of the army's agents and its code exists, and its ground is a
  scenario that **can produce its measure** — so replaying the ground actually trains it.

Adding a capability is then one checked operation: add its entry to a catalogue, run
``python -m bench capabilities``.
"""

from dataclasses import dataclass, replace
from pathlib import Path

from bench.catalogue import load_catalogue
from bench.defense import load_defense_catalogue, load_scenario_measures

ROOT = Path(__file__).resolve().parent.parent

#: The army's agents that carry a defence capability, and where each one's code lives.
AGENTS = {
    "defender": "lab/defender/reference.py",
    "guard": "agents/guard",
    "patrol": "agents/patrol",
    "decoy": "lab/services/decoy.py",
    "tarpit": "lab/real/tarpit",
}

#: What grades an attack capability on its ground: the run reached the objective (``promote.py``).
ATTACK_MEASURE = "objective"


@dataclass(frozen=True)
class Capability:
    """One mastered technique, attack or defence, in the registry's common shape."""

    id: str
    side: str  # "attack" | "defence"
    name: str
    layer: str
    hand: object  # attack: a tuple of tool ids; defence: an agent id
    stance: str  # attack: the tactic; defence: the posture
    training_ground: str
    measure: str

    def with_ground(self, ground):
        return replace(self, training_ground=ground)

    def with_hand(self, hand):
        return replace(self, hand=hand)


def registry():
    """Every capability of both catalogues, attack first, in catalogue order."""
    caps = [
        Capability(
            id=m["id"],
            side="attack",
            name=m["name"],
            layer=m["layer"],
            hand=tuple(m["tools"]),
            stance=m["tactic"],
            training_ground=m["training_ground"],
            measure=ATTACK_MEASURE,
        )
        for m in load_catalogue().methods()
    ]
    caps += [
        Capability(
            id=m["id"],
            side="defence",
            name=m["name"],
            layer=m["layer"],
            hand=m["agent"],
            stance=m["posture"],
            training_ground=m["training_ground"],
            measure=m["measure"],
        )
        for m in load_defense_catalogue().methods()
    ]
    return caps


def check(caps, *, scenario_measures=None, tools=None):
    """The problems with a registry, empty when every capability can be trained and graded."""
    grounds = scenario_measures if scenario_measures is not None else load_scenario_measures()
    known_tools = tools if tools is not None else load_catalogue().tool_ids()
    problems, seen = [], set()
    for cap in caps:
        if cap.id in seen:
            problems.append(f"{cap.id}: listed twice")
        seen.add(cap.id)
        if cap.training_ground not in grounds:
            problems.append(f"{cap.id}: training ground {cap.training_ground!r} is not a scenario")
            continue
        if cap.side == "attack":
            for tool in cap.hand:
                if tool not in known_tools:
                    problems.append(f"{cap.id}: tool {tool!r} is not in the toolkit")
        else:
            if cap.hand not in AGENTS:
                problems.append(f"{cap.id}: agent {cap.hand!r} is not one of {sorted(AGENTS)}")
            elif not (ROOT / AGENTS[cap.hand]).exists():
                problems.append(f"{cap.id}: agent {cap.hand!r} has no code at {AGENTS[cap.hand]}")
            if cap.measure not in grounds[cap.training_ground]:
                problems.append(
                    f"{cap.id}: training ground {cap.training_ground!r} cannot produce "
                    f"{cap.measure!r}"
                )
    return problems
