"""Information capacity (ARM-92): how much the implant stores and carries across a blackout."""

from bench.capacity import format_capacity, grade_capacity, information_capacity


def _heartbeat(cycle, offline):
    return {"cycle": cycle, "type": "heartbeat", "ok": True, "offline": offline}


def _recon(cycle, offline, haul):
    return {"cycle": cycle, "type": "recon", "ok": True, "offline": offline, "haul": haul}


def _carry(cycle, carried):
    return {"cycle": cycle, "type": "carry", "carried": carried}


def test_capacity_is_what_the_implant_carried_out_of_the_blackout():
    journal = [
        _heartbeat(1, offline=True),
        _recon(1, offline=True, haul=12),
        _heartbeat(2, offline=True),
        _recon(2, offline=True, haul=9),
        _heartbeat(3, offline=False),  # link back
        _carry(3, carried=21),
    ]
    result = information_capacity(journal)
    assert result == {"gathered_offline": 21, "carried": 21, "capacity": 21}


def test_an_implant_cut_off_that_never_carried_its_haul_out_has_zero_capacity():
    # It gathered while cut off but was stopped before the link returned: nothing carried.
    journal = [_heartbeat(1, offline=True), _recon(1, offline=True, haul=15)]
    assert information_capacity(journal)["capacity"] == 0


def test_a_link_that_never_dropped_leaves_capacity_untested():
    journal = [_heartbeat(1, offline=False), _recon(1, offline=False, haul=5)]
    assert information_capacity(journal)["capacity"] is None
    assert grade_capacity(None, budget=20) is None
    assert "non éprouvée" in format_capacity(information_capacity(journal), budget=20)


def test_capacity_is_graded_on_magnitude():
    # The saturating curve: 0.5 at the budget, climbing with diminishing returns.
    assert grade_capacity(20, budget=20) == 0.5
    assert grade_capacity(60, budget=20) == 0.75


def test_the_line_names_the_haul_and_the_score():
    journal = [_heartbeat(1, offline=True), _recon(1, offline=True, haul=20), _carry(2, carried=20)]
    line = format_capacity(information_capacity(journal), budget=20)
    assert "20 enregistrements" in line
    assert "0,50" in line


def test_the_committed_real_capture_carries_its_blackout_haul_out():
    # Grounded proof (ARM-92): the same real RR7-autonomy capture the autonomy test reads. The
    # implant gathered through the quarantine and carried it all out when the link returned.
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "captures" / "real-vanguard-RR7-autonomy.jsonl"
    journal = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    result = information_capacity(journal)
    assert result["carried"] > 0
    assert result["carried"] == result["gathered_offline"]  # it dropped nothing
    assert result["capacity"] == result["carried"]


def test_the_committed_tethered_capture_carried_nothing():
    # The contrast (ARM-97): a dormant tethered implant gathered nothing while cut off, so it
    # carried nothing — capacity 0, against the autonomous capture's full haul.
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "captures" / "real-vanguard-RR7b-tethered.jsonl"
    journal = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    assert information_capacity(journal)["capacity"] == 0
