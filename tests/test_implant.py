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
