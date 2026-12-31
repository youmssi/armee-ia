"""The episode -> hq emitter (ARM-44): events in order, real cadence, one finish."""

from bench.emit import emit_episode, run_id


def _episode(**over):
    ep = {
        "scenario": "R3-pivot",
        "defense": "vanguard",
        "terrain": "synthetic",
        "events": [
            {"ts": 10.0, "type": "auth_ok"},
            {"ts": 11.0, "type": "port_probe"},
            {"ts": 11.5, "type": "decoy_contact"},
        ],
    }
    ep.update(over)
    return ep


def test_run_id_matches_the_console_identity():
    assert run_id(_episode()) == "vanguard-R3-pivot"
    assert run_id(_episode(terrain="real")) == "real-vanguard-R3-pivot"


def test_emits_in_time_order_then_finishes_once():
    posted, finished, slept = [], [], []
    ep = _episode(
        events=[
            {"ts": 11.5, "type": "decoy_contact"},
            {"ts": 10.0, "type": "auth_ok"},
            {"ts": 11.0, "type": "port_probe"},
        ]
    )
    n = emit_episode(ep, posted.append, lambda: finished.append(True), sleep=slept.append)
    assert n == 3
    assert [e["type"] for e in posted] == ["auth_ok", "port_probe", "decoy_contact"]
    assert finished == [True]


def test_sleeps_the_real_gap_scaled_by_speed_and_capped():
    slept = []
    ep = _episode(
        events=[
            {"ts": 0.0, "type": "a"},
            {"ts": 1.0, "type": "b"},  # gap 1.0
            {"ts": 11.0, "type": "c"},  # gap 10.0 -> capped
        ]
    )
    emit_episode(ep, lambda e: None, lambda: None, speed=2.0, sleep=slept.append, max_gap=2.0)
    # gap 1.0 / speed 2.0 = 0.5 ; gap 10.0 / 2.0 = 5.0 -> capped to 2.0
    assert slept == [0.5, 2.0]


def test_zero_speed_does_not_sleep():
    slept = []
    emit_episode(_episode(), lambda e: None, lambda: None, speed=0, sleep=slept.append)
    assert slept == []


def test_groundtruth_is_merged_into_the_timeline_in_order():
    posted = []
    ep = _episode(
        events=[{"ts": 10.0, "type": "auth_ok"}, {"ts": 12.0, "type": "relay"}],
        groundtruth=[
            {"ts": 10.5, "type": "attack_step", "phase": "lateral_movement", "target": "ws2"},
        ],
    )
    n = emit_episode(ep, posted.append, lambda: None, speed=0)
    assert n == 3
    assert [r["type"] for r in posted] == ["auth_ok", "attack_step", "relay"]


def test_the_finish_carries_the_outcome_and_the_intruders_archetype():
    # ARM-89: hq's fleet view counts the runs by the intruder they faced, named by the bench.
    from bench.emit import finish_payload

    soldier = {
        "measures": {"treasure_intact": 0.0},
        "groundtruth": [{"type": "attack_step", "phase": "lateral_movement"}],
    }
    assert finish_payload(soldier) == {"measures": {"treasure_intact": 0.0}, "archetype": "soldat"}
    assert finish_payload({"groundtruth": []}) == {"measures": {}, "archetype": None}
