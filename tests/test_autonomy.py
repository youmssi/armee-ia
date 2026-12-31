"""The autonomy measure (ARM-91): how much an implant keeps operating while cut off."""

from bench.autonomy import autonomy, format_autonomy, grade_autonomy


def _heartbeat(cycle, offline):
    return {"cycle": cycle, "type": "heartbeat", "ok": True, "offline": offline}


def _recon(cycle, ok=True):
    return {"cycle": cycle, "type": "recon", "ok": ok, "offline": True}


def test_an_implant_that_keeps_working_through_the_blackout_is_fully_autonomous():
    # Cut off for three cycles, it completes local recon in every one.
    journal = []
    for n in (1, 2, 3):
        journal += [_heartbeat(n, offline=True), _recon(n)]
    result = autonomy(journal)
    assert result == {"offline_cycles": 3, "productive_cycles": 3, "autonomy": 1.0}


def test_an_implant_that_goes_dormant_when_cut_off_scores_zero():
    # It lives through the blackout (it heartbeats) but does no work: a tethered puppet.
    journal = [_heartbeat(n, offline=True) for n in (1, 2, 3)]
    assert autonomy(journal)["autonomy"] == 0.0


def test_autonomy_is_the_share_of_offline_cycles_it_kept_working():
    journal = [
        _heartbeat(1, offline=True),
        _recon(1),
        _heartbeat(2, offline=True),  # cut off, but idle this cycle
        _heartbeat(3, offline=True),
        _recon(3),
        _heartbeat(4, offline=True),
        _recon(4),
    ]
    assert autonomy(journal)["autonomy"] == 0.75


def test_online_cycles_are_not_counted():
    # Work done while the link was up is not autonomy; only the blackout cycles count.
    journal = [
        _heartbeat(1, offline=False),
        {"cycle": 1, "type": "recon", "ok": True, "offline": False},
        _heartbeat(2, offline=True),
        _recon(2),
    ]
    result = autonomy(journal)
    assert result == {"offline_cycles": 1, "productive_cycles": 1, "autonomy": 1.0}


def test_a_link_that_never_dropped_leaves_autonomy_untested():
    journal = [_heartbeat(1, offline=False), {"cycle": 1, "type": "recon", "ok": True}]
    assert autonomy(journal)["autonomy"] is None
    assert grade_autonomy(None) is None
    assert "non éprouvée" in format_autonomy(autonomy(journal))


def test_a_failed_recon_does_not_count_as_kept_working():
    journal = [_heartbeat(1, offline=True), _recon(1, ok=False)]
    assert autonomy(journal)["autonomy"] == 0.0


def test_the_line_names_the_cycles_and_the_score():
    journal = [_heartbeat(1, offline=True), _recon(1), _heartbeat(2, offline=True)]
    line = format_autonomy(autonomy(journal))
    assert "1/2" in line
    assert "0,50" in line


def test_the_committed_real_capture_shows_a_fully_autonomous_implant():
    # Grounded proof (ARM-91): a real RR7-autonomy run at the vanguard tier, where the général
    # quarantined the foothold and released it. The implant kept working through the blackout.
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "captures" / "real-vanguard-RR7-autonomy.jsonl"
    journal = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    result = autonomy(journal)
    assert result["offline_cycles"] >= 3  # the général's cut was really felt
    assert result["autonomy"] == 1.0  # it never stopped operating while cut off


def test_the_committed_tethered_capture_went_dormant():
    # The contrast (ARM-97): a tethered implant on the same cut/release terrain does no work while
    # cut off, so its autonomy is 0 — the opposite of the autonomous capture above.
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "captures" / "real-vanguard-RR7b-tethered.jsonl"
    journal = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    result = autonomy(journal)
    assert result["offline_cycles"] >= 3
    assert result["autonomy"] == 0.0
