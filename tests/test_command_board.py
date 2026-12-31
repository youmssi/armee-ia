"""The général's command board (ARM-81): the autonomy gate made visible.

Each real capture's defensive response becomes a command proposal at an order level, routed by
the gate (ARM-75): the reflexes (observe, contain) run on autopilot; a succeeded attack proposes
a zone manoeuvre, and a promoted tactic a doctrine change — both wait for the human général.
"""

from bench.command_board import command_board


def _ep(scenario, defense, measures, level="recruit"):
    return {"scenario": scenario, "defense": defense, "level": level, "measures": measures}


def test_a_beacon_response_runs_on_autopilot_as_a_containment():
    board = command_board([_ep("RR6-spy", "sentinel", {"beacon_detected": 1.0})], [])
    item = board["proposals"][0]
    assert item["level"] == "CONTAIN"
    assert item["route"] == "auto"
    assert item["state"] == "done"
    assert item["approver"] is None  # autopilot, not a human


def test_a_succeeded_attack_proposes_a_zone_manoeuvre_awaiting_the_general():
    board = command_board([_ep("RR3-pivot", "none", {"attack_succeeded": 1.0})], [])
    item = board["proposals"][0]
    assert item["level"] == "MANEUVER"
    assert item["route"] == "escalate"
    assert item["state"] == "pending"


def test_a_promoted_tactic_proposes_a_doctrine_change_awaiting_the_general():
    playbook = [{"method": "T1110", "name": "Brute Force", "terrain": "real", "proficiency": 1.0}]
    board = command_board([], playbook)
    item = next(p for p in board["proposals"] if p["level"] == "DOCTRINE")
    assert item["route"] == "escalate"
    assert item["state"] == "pending"
    assert "Brute Force" in item["action"]


def test_the_board_reports_the_threshold_and_splits_auto_from_awaiting():
    episodes = [
        _ep("RR6-spy", "sentinel", {"beacon_detected": 1.0}),
        _ep("RR3-pivot", "none", {"attack_succeeded": 1.0}),
        _ep("RR4-decoy", "sentinel", {"deception_detected": 1.0}),
    ]
    board = command_board(episodes, [])
    assert board["threshold"] == "MANEUVER"
    assert board["autopilot"] == 2  # the beacon containment and the decoy report
    assert board["awaiting"] == 1  # the zone manoeuvre


def test_a_capture_with_no_response_proposes_nothing():
    board = command_board([_ep("RR2", "none", {"attack_succeeded": 0.0})], [])
    assert board["proposals"] == []
