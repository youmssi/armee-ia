"""The capability registry (ARM-86, Arc C, ADR-028): every technique the army masters, attack or
defence, is one capability = the hand that carries it out (a tool or an agent) + its posture or
tactic + its training ground + the measure that grades it. Adding one is a checked operation: the
registry refuses a capability whose hand does not exist or whose ground cannot measure it.
"""

from bench.capabilities import AGENTS, ROOT, check, registry


def test_the_registry_lists_every_attack_and_defence_method_once():
    caps = registry()
    ids = [c.id for c in caps]
    assert len(ids) == len(set(ids))
    assert {c.side for c in caps} == {"attack", "defence"}
    assert "T1110" in ids and "D-CIEL" in ids


def test_the_registry_is_sound():
    assert check(registry()) == []


def test_every_defence_capability_names_an_agent_that_exists_in_the_code():
    for cap in registry():
        if cap.side == "defence":
            assert cap.hand in AGENTS, cap.id
            assert (ROOT / AGENTS[cap.hand]).exists(), cap.hand


def test_a_ground_that_cannot_produce_the_measure_is_refused():
    caps = registry()
    bad = next(c for c in caps if c.id == "D-EPUISER")
    broken = [c for c in caps if c.id != bad.id] + [bad.with_ground("R1-scan")]
    assert any("D-EPUISER" in p and "R1-scan" in p for p in check(broken))


def test_an_unknown_agent_is_refused():
    caps = registry()
    bad = next(c for c in caps if c.side == "defence")
    broken = [c for c in caps if c.id != bad.id] + [bad.with_hand("ninja")]
    assert any(bad.id in p and "ninja" in p for p in check(broken))


def test_an_attack_tool_the_toolkit_does_not_have_is_refused():
    caps = registry()
    bad = next(c for c in caps if c.side == "attack")
    broken = [c for c in caps if c.id != bad.id] + [bad.with_hand(("teleport",))]
    assert any(bad.id in p and "teleport" in p for p in check(broken))
