"""The episode is one run captured whole for the console to replay (ARM-18). build_episode is
pure, so these need no container engine."""

import pytest

from bench.episode import build_episode


def test_an_episode_orders_events_and_ground_truth_and_spans_the_run():
    events = [
        {"ts": 5.0, "type": "detection", "host": "defender", "src": "10.66.1.66"},
        {"ts": 2.0, "type": "treasure_access", "host": "treasure", "src": "10.66.3.22"},
    ]
    groundtruth = [
        {"ts": 1.0, "phase": "initial_access", "target": "ws2", "ok": True},
        {"ts": 8.0, "phase": "objective", "ok": True},
    ]
    episode = build_episode(
        "R2-foothold",
        "recruit",
        "reference",
        42,
        events,
        groundtruth,
        {
            "detected": 1.0,
        },
    )

    assert episode["scenario"] == "R2-foothold"
    assert episode["level"] == "recruit"
    assert episode["defense"] == "reference"
    assert episode["seed"] == 42
    # The clock starts at the first thing that happened and spans to the last.
    assert episode["t0"] == 1.0
    assert episode["duration_s"] == 7.0
    # Both streams come out sorted by time, ready to replay.
    assert [e["ts"] for e in episode["events"]] == [2.0, 5.0]
    assert [g["ts"] for g in episode["groundtruth"]] == [1.0, 8.0]
    assert episode["measures"] == {"detected": 1.0}
    # A run is synthetic unless the capture says otherwise (ARM-20).
    assert episode["terrain"] == "synthetic"


def test_an_episode_records_the_real_terrain_when_asked():
    groundtruth = [{"ts": 1.0, "phase": "initial_access", "target": "ws2", "ok": True}]
    episode = build_episode(
        "RR3-pivot", "recruit", "reference", 7, [], groundtruth, {}, terrain="real"
    )
    assert episode["terrain"] == "real"


def test_an_episode_needs_an_attack_to_have_happened():
    with pytest.raises(ValueError):
        build_episode("R1-scan", "recruit", "none", 1, [], [], {})


def test_an_episode_carries_the_attack_plan_when_there_is_one():
    from bench.episode import build_episode

    gt = [{"ts": 1.0, "type": "attack_step", "phase": "initial_access", "ok": True}]
    with_plan = build_episode("RRC", "ai_adversary", "vanguard", 1, [], gt, {}, intent=["recon"])
    assert with_plan["intent"] == ["recon"]
    assert "intent" not in build_episode("RR2", "recruit", "none", 1, [], gt, {})
