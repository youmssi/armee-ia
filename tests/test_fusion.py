"""Intelligence fusion step one (ARM-93): tag a reconstituted fragment by confidence."""

from bench.fusion import CONFIRMED, PARTIAL, format_fusion, reconstitute, tag_fragments


def _recon(cycle, offline, haul=10):
    return {"cycle": cycle, "type": "recon", "ok": True, "offline": offline, "haul": haul}


def _carry(cycle, carried):
    return {"cycle": cycle, "type": "carry", "carried": carried}


def test_a_live_fragment_is_confirmed_and_a_carried_one_is_partial():
    journal = [
        _recon(1, offline=False),
        _recon(2, offline=True),
        _carry(3, carried=10),
    ]
    tags = tag_fragments(journal)
    assert [(f["cycle"], f["quality"], f["confidence"]) for f in tags] == [
        (1, "confirmed", CONFIRMED),
        (2, "partial", PARTIAL),
    ]


def test_a_blackout_fragment_never_carried_out_is_lost_not_in_the_picture():
    # The implant was stopped before the link returned: nothing reached hq.
    journal = [_recon(1, offline=False), _recon(2, offline=True)]
    tags = tag_fragments(journal)
    assert [f["cycle"] for f in tags] == [1]  # only the live fragment


def test_the_picture_counts_firm_against_reconstituted():
    journal = [
        _recon(1, offline=False, haul=10),
        _recon(2, offline=True, haul=20),
        _recon(3, offline=True, haul=20),
        _carry(4, carried=40),
        _recon(4, offline=False, haul=10),
    ]
    result = reconstitute(journal)
    assert result["confirmed"] == 2
    assert result["partial"] == 2
    assert result["confirmed_records"] == 20
    assert result["partial_records"] == 40
    assert result["partial_share"] == 40 / 60


def test_an_empty_picture_has_no_partial_share():
    assert reconstitute([])["partial_share"] is None
    assert "aucun fragment" in format_fusion(reconstitute([]))


def test_the_line_names_the_counts_and_the_partial_share():
    journal = [_recon(1, offline=False, haul=10), _recon(2, offline=True, haul=10), _carry(3, 10)]
    line = format_fusion(reconstitute(journal))
    assert "1 fragments confirmés, 1 partiels" in line
    assert "0,50" in line


def test_the_committed_real_capture_marks_the_blackout_haul_partial():
    # Grounded proof (ARM-93): the same real RR7-autonomy capture. The four blackout fragments it
    # carried in are partial; what hq saw live is confirmed.
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "captures" / "real-vanguard-RR7-autonomy.jsonl"
    journal = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    result = reconstitute(journal)
    assert result["partial"] >= 3  # the blackout fragments, marked reconstituted
    assert result["confirmed"] >= 1  # what hq saw live
    assert 0.0 < result["partial_share"] < 1.0
