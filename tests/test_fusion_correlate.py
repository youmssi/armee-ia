"""Correlating two patrols' halves of one in-lab flow into one exchange (ARM-94)."""

from bench.fusion import CONFIRMED, PARTIAL, correlate, format_correlation


def _flow(host, local, remote):
    return {"type": "flow", "host": host, "local": local, "remote": remote}


def test_two_patrols_that_each_saw_one_leg_make_one_confirmed_exchange():
    # ws2 dialled ws1:2222 from its ephemeral port; each host's patrol saw its own leg.
    events = [
        _flow("ws2", "10.66.2.22:41394", "10.66.2.21:2222"),
        _flow("ws1", "10.66.2.21:2222", "10.66.2.22:41394"),
    ]
    result = correlate(events)
    assert result["confirmed"] == 1
    assert result["half"] == 0
    exchange = result["exchanges"][0]
    assert exchange["endpoints"] == ["10.66.2.21:2222", "10.66.2.22:41394"]
    assert exchange["hosts"] == ["ws1", "ws2"]
    assert exchange["confidence"] == CONFIRMED


def test_a_flow_only_one_patrol_saw_is_a_half():
    events = [_flow("ws2", "10.66.2.22:41394", "10.66.2.21:2222")]
    result = correlate(events)
    assert result["confirmed"] == 0
    assert result["half"] == 1
    assert result["exchanges"][0]["confidence"] == PARTIAL


def test_beacon_and_other_events_are_ignored():
    events = [
        {"type": "beacon", "host": "ws2", "src": "10.66.2.22", "dst": "10.66.2.2", "dport": 8888},
        {"type": "detection", "host": "defender"},
    ]
    assert correlate(events)["exchanges"] == []
    assert "aucun flux" in format_correlation(correlate(events))


def test_the_line_counts_confirmed_against_halves():
    events = [
        _flow("ws2", "10.66.2.22:41394", "10.66.2.21:2222"),
        _flow("ws1", "10.66.2.21:2222", "10.66.2.22:41394"),
        _flow("ws2", "10.66.2.22:50000", "10.66.3.30:5432"),  # db has no patrol: a half
    ]
    result = correlate(events)
    assert (result["confirmed"], result["half"]) == (1, 1)
    assert "2 flux, 1 confirmés des deux bouts, 1 à une seule moitié" in format_correlation(result)


def test_the_committed_real_flow_capture_confirms_from_both_ends():
    # Grounded proof (ARM-94): two real patrols, on ws1 and ws2, each reported their leg of one
    # held ws2 -> ws1 connection. hq joins the halves into one confirmed exchange.
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "captures" / "real-sentinel-flow.jsonl"
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    result = correlate(events)
    assert result["confirmed"] == 1
    assert result["half"] == 0
    assert result["exchanges"][0]["hosts"] == ["ws1", "ws2"]
