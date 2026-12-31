"""The fusion payoff (ARM-95): a confirmed flow raises the implant's partial fragments."""

from bench.fusion import fuse


def _recon(cycle, offline, haul=10):
    return {"cycle": cycle, "type": "recon", "ok": True, "offline": offline, "haul": haul}


def _carry(cycle, carried):
    return {"cycle": cycle, "type": "carry", "carried": carried}


def _flow(host, local, remote):
    return {"type": "flow", "host": host, "local": local, "remote": remote}


def _both_ends_flow(a_host, b_host):
    return [
        _flow(a_host, "10.66.2.22:40000", "10.66.2.21:2222"),
        _flow(b_host, "10.66.2.21:2222", "10.66.2.22:40000"),
    ]


def _journal_with_blackout():
    # Two live fragments, two gathered during a blackout and carried out.
    return [
        _recon(1, offline=False, haul=10),
        _recon(2, offline=True, haul=10),
        _recon(3, offline=True, haul=10),
        _carry(4, carried=20),
        _recon(4, offline=False, haul=10),
    ]


def test_a_confirmed_flow_from_the_host_raises_its_partial_fragments():
    result = fuse(_journal_with_blackout(), _both_ends_flow("ws2", "ws1"), host="ws2")
    assert result["corroborated"] is True
    assert result["lifted"] == 2  # the two blackout fragments
    assert result["lifted_records"] == 20
    assert result["confirmed"] == 4  # two live plus the two lifted
    assert result["partial"] == 0


def test_without_a_corroborating_flow_the_fragments_stay_partial():
    # The flow is only a half (one patrol), so nothing is confirmed.
    half = [_flow("ws2", "10.66.2.22:40000", "10.66.2.21:2222")]
    result = fuse(_journal_with_blackout(), half, host="ws2")
    assert result["corroborated"] is False
    assert result["lifted"] == 0
    assert result["partial"] == 2


def test_a_flow_for_another_host_does_not_raise_this_host_fragments():
    result = fuse(_journal_with_blackout(), _both_ends_flow("ws1", "db"), host="ws2")
    assert result["corroborated"] is False
    assert result["partial"] == 2


def test_the_committed_real_captures_fuse_into_a_firm_picture():
    # Grounded (ARM-95): the real implant journal (its blackout haul, ARM-92) and the real
    # two-patrol flow capture (ARM-94) for ws2. The confirmed flow raises the carried fragments.
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent / "captures"
    journal = [
        json.loads(x)
        for x in (root / "real-vanguard-RR7-autonomy.jsonl").read_text().splitlines()
        if x
    ]
    flows = [
        json.loads(x) for x in (root / "real-sentinel-flow.jsonl").read_text().splitlines() if x
    ]
    result = fuse(journal, flows, host="ws2")
    assert result["corroborated"] is True
    assert result["lifted"] >= 3
    assert result["partial"] == 0
