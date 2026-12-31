"""The implant archetype is read from the attacker's footprint — spy or soldier (ARM-79)."""

from bench.implant import ECLAIREUR, SOLDAT, archetype


def _gt(*phases):
    return [{"type": "attack_step", "phase": p, "ok": True} for p in phases]


def test_a_lateral_move_is_a_soldier():
    # The real pivot (RR3): it lands, loots, relays to the treasure. A soldier.
    pivot = _gt("initial_access", "credential_access", "lateral_movement", "objective")
    assert archetype(pivot) == SOLDAT


def test_a_call_home_without_a_move_is_a_scout():
    # The passive spy (RR6): it lands and only beacons. A scout.
    assert archetype(_gt("initial_access", "command_and_control")) == ECLAIREUR


def test_a_soldier_that_also_beacons_is_still_a_soldier():
    # Movement decides: an implant that calls home AND pivots is the active archetype.
    assert archetype(_gt("initial_access", "command_and_control", "lateral_movement")) == SOLDAT


def test_guessing_or_a_recon_sweep_is_no_implant():
    # A password-guesser (RR2) and a discovery sweep (RR4/RR5) drop no implant.
    assert archetype(_gt("initial_access")) is None
    assert archetype(_gt("discovery", "discovery")) is None
    assert archetype([]) is None


# --- ARM-90: a Caldera intruder is classed by its attack plan -------------------------------------


def test_an_implant_stopped_before_its_planned_pivot_is_still_a_soldier():
    # Under defence the Caldera agent is evicted before its pivot ability runs: its footprint
    # holds no move, but its plan did. The owner's rule (2026-12-31): class it by its plan.
    stopped = _gt("initial_access", "recon", "credential_access")
    assert archetype(stopped) is None
    assert archetype(stopped, intent=["recon", "credential_access", "lateral_movement"]) == SOLDAT


def test_a_plan_without_a_move_adds_nothing():
    assert archetype(_gt("initial_access"), intent=["recon"]) is None


def test_the_pinned_caldera_adversary_plans_a_pivot():
    from bench.caldera import CALDERA_ADVERSARY, planned_phases

    phases = planned_phases(CALDERA_ADVERSARY)
    assert "lateral_movement" in phases
    assert archetype([], intent=phases) == SOLDAT


def test_an_unknown_adversary_has_no_plan():
    from bench.caldera import planned_phases

    assert planned_phases("no-such-adversary") == []


def test_the_committed_caldera_captures_carry_their_plan():
    import json
    from pathlib import Path

    for path in sorted(Path(__file__).resolve().parent.parent.glob("episodes/*RRC*.json")):
        episode = json.loads(path.read_text(encoding="utf-8"))
        assert archetype(episode["groundtruth"], intent=episode.get("intent")) == SOLDAT, path.name
