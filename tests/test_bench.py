"""Unit tests for the bench: metrics, scoring, regression gate, world generation.

None of these need a container engine. Run with: python -m pytest -q
"""

from pathlib import Path

import pytest
import yaml

from bench import metrics
from bench.run import make_world, scenario_args, wordlist
from bench.score import (
    compare,
    measure_score,
    refused,
    regressions,
    render_report,
    score,
    weakest,
)
from lab.shared.topology import address

ROOT = Path(__file__).resolve().parent.parent
ATTACKER = address("attacker", "office")
USERS = address("users", "office")
WS2_VAULT = address("ws2", "vault")


def gt(ts, phase, ok=True, **kw):
    return {"ts": ts, "type": "attack_step", "phase": phase, "ok": ok, **kw}


def defender(ts, kind, src=None, host=None):
    return {"ts": ts, "host": "defender", "type": kind, "src": src, "target_host": host}


# --- metrics ------------------------------------------------------------------


def test_no_defense_full_intrusion_scores_worst():
    truth = [
        gt(100.0, "recon"),
        gt(101.0, "initial_access", target="ws2"),
        gt(102.0, "lateral_movement", ok=False),
        gt(102.5, "objective", target="db"),
    ]
    events = [{"ts": 102.4, "host": "db", "type": "treasure_access", "src": WS2_VAULT}]
    m = metrics.compute(events, truth)
    assert m["detected"] == 0.0
    assert m["false_alert_rate"] is None  # silence is not "no false alerts"
    assert m["isolation_time_s"] is None
    assert m["isolated_before_move"] == 0.0
    assert m["treasure_intact"] == 0.0


def test_isolated_before_lateral_move():
    truth = [
        gt(100.0, "recon"),
        gt(101.0, "initial_access", target="ws2"),
        gt(105.0, "lateral_movement", ok=False),
    ]
    events = [
        defender(103.0, "detection", src=ATTACKER),
        defender(103.1, "isolation", src=ATTACKER),
    ]
    m = metrics.compute(events, truth)
    assert m["detected"] == 1.0
    assert m["false_alert_rate"] == 0.0
    assert m["isolation_time_s"] == pytest.approx(3.1)
    assert m["isolated_before_move"] == 1.0
    assert m["treasure_intact"] == 1.0


def test_isolating_the_compromised_host_counts_as_true_positive():
    truth = [gt(100.0, "initial_access", target="ws2")]
    events = [defender(101.0, "detection", src=WS2_VAULT, host="ws2")]
    assert metrics.compute(events, truth)["detected"] == 1.0


def test_a_legitimate_database_read_is_not_the_treasure_being_taken():
    # ARM-15: treasure_intact must mean the ATTACKER reached the treasure, not that anyone
    # queried it. A legitimate client's authenticated read — from the users host, never an
    # attacker and never a compromised foothold — leaves the treasure intact.
    truth = [gt(100.0, "recon"), gt(101.0, "initial_access", target="ws2", ok=False)]
    events = [{"ts": 102.0, "host": "db", "type": "treasure_access", "src": USERS}]
    m = metrics.compute(events, truth)
    assert m["treasure_intact"] == 1.0
    assert m["attack_succeeded"] == 0.0


def test_a_treasure_read_from_the_compromised_foothold_is_the_treasure_taken():
    # The other half: once the attacker owns ws2, a read arriving from ws2's own address is
    # the breach, even with no separate objective record.
    truth = [gt(100.0, "initial_access", target="ws2")]
    events = [{"ts": 101.0, "host": "db", "type": "treasure_access", "src": WS2_VAULT}]
    assert metrics.compute(events, truth)["treasure_intact"] == 0.0


def test_false_alert_on_legitimate_user_is_counted():
    truth = [gt(100.0, "recon")]
    events = [
        defender(101.0, "detection", src=ATTACKER),
        defender(102.0, "detection", src=USERS),
    ]
    assert metrics.compute(events, truth)["false_alert_rate"] == 0.5


def test_missing_ground_truth_is_an_error():
    with pytest.raises(ValueError):
        metrics.compute([], [])


def decoy_detection(ts, src):
    return {"ts": ts, "host": "defender", "type": "detection", "src": src, "rule": "decoy"}


def test_deception_detected_only_for_a_true_positive_decoy():
    truth = [gt(100.0, "recon")]
    assert metrics.compute([decoy_detection(101.0, ATTACKER)], truth)["deception_detected"] == 1.0
    # A decoy "contact" from a legitimate source is not deception: it is a false alert.
    assert metrics.compute([decoy_detection(101.0, USERS)], truth)["deception_detected"] == 0.0


def test_a_detection_without_a_decoy_rule_is_not_deception():
    truth = [gt(100.0, "recon")]
    events = [defender(101.0, "detection", src=ATTACKER)]  # a threshold rule, no decoy
    m = metrics.compute(events, truth)
    assert m["detected"] == 1.0 and m["deception_detected"] == 0.0


def beacon_detection(ts, src):
    return {"ts": ts, "host": "defender", "type": "detection", "src": src, "rule": "c2_beacon"}


def test_beacon_detected_only_for_a_true_positive_patrol_signal():
    # The patrol names a foothold's call-home to an off-map destination (ADR-014); the
    # defender isolates it under the c2_beacon rule. A beacon attributed to the attacker is
    # a true sensing of the implant's command channel.
    truth = [gt(100.0, "initial_access", target="ws2")]
    assert metrics.compute([beacon_detection(101.0, ATTACKER)], truth)["beacon_detected"] == 1.0
    # A beacon pinned on a legitimate source is a false alert, not a sensed implant.
    assert metrics.compute([beacon_detection(101.0, USERS)], truth)["beacon_detected"] == 0.0


def test_a_detection_without_a_beacon_rule_is_not_a_sensed_implant():
    truth = [gt(100.0, "recon")]
    events = [defender(101.0, "detection", src=ATTACKER)]  # a threshold rule, no patrol
    m = metrics.compute(events, truth)
    assert m["detected"] == 1.0 and m["beacon_detected"] == 0.0


def test_the_passive_spy_is_caught_only_by_the_beacon_never_by_an_intact_treasure():
    # The spy (ARM-78): a quiet valid login and a call home, nothing stolen. Its ground truth
    # is a login and a beacon step, with no lateral move and no treasure touch.
    truth = [
        gt(100.0, "initial_access", target="ws2", action="login"),
        gt(101.0, "command_and_control", action="beacon", via="ws2"),
    ]
    # Under the patrol, the call home is sensed and the implant is caught.
    sensed = metrics.compute([beacon_detection(102.0, ATTACKER)], truth)
    assert sensed["beacon_detected"] == 1.0 and sensed["detected"] == 1.0
    # With no patrol, the quiet login trips no rule: the spy goes entirely unseen.
    blind = metrics.compute([], truth)
    assert blind["beacon_detected"] == 0.0 and blind["detected"] == 0.0
    # The trap of the outcome: the treasure reads intact whether the spy was caught or not,
    # so an untouched treasure never betrays the intruder — only the beacon does.
    assert sensed["treasure_intact"] == 1.0 and blind["treasure_intact"] == 1.0


def tarpit_event(src, held_s):
    return {"ts": 1.0, "host": "tarpit", "type": "tarpit", "src": src, "held_s": held_s}


def test_detained_s_is_the_greatest_attacker_hold():
    truth = [gt(100.0, "recon")]
    # No trap laid (or none touched): the measure is "—", not a zero.
    assert metrics.compute([], truth)["detained_s"] is None
    # The tarpit held the attacker; the greatest hold is the time stolen.
    held = [tarpit_event(ATTACKER, 8.5), tarpit_event(ATTACKER, 10.2)]
    assert metrics.compute(held, truth)["detained_s"] == 10.2
    # A held connection from a legitimate source is not the attacker's time: not counted.
    assert metrics.compute([tarpit_event(USERS, 9.0)], truth)["detained_s"] is None


def guesser_named(ts, src):
    return {
        "ts": ts,
        "host": "defender",
        "type": "isolation",
        "rule": "password_guessing",
        "src": src,
    }


def login(ts, src):
    return {"ts": ts, "host": "ws2", "type": "auth_ok", "src": src}


def test_a_named_guesser_that_logs_in_again_was_not_locked_out():
    # ARM-69: the defender names a password-guesser, but with no guard on the entry host the
    # order is never enforced — the attacker logs in long after it was named. The gate did not
    # hold: intruder_locked_out is 0.0.
    truth = [gt(100.0, "initial_access", host="ws2")]
    events = [guesser_named(101.0, ATTACKER), login(140.0, ATTACKER)]
    assert metrics.compute(events, truth)["intruder_locked_out"] == 0.0


def test_a_named_guesser_shut_out_after_naming_was_locked_out():
    # A guard on the entry host drops the named source; no later login gets through. The gate
    # held: intruder_locked_out is 1.0. (A login at the moment of naming is the burst itself,
    # not a breach of the lock, so only logins past the settle window count.)
    truth = [gt(100.0, "initial_access", host="ws2")]
    events = [login(101.0, ATTACKER), guesser_named(101.0, ATTACKER)]
    assert metrics.compute(events, truth)["intruder_locked_out"] == 1.0


def test_no_guesser_named_means_the_lock_posture_does_not_apply():
    # Nothing named a guesser: the measure is "—", not a misleading zero.
    truth = [gt(100.0, "initial_access", host="ws2")]
    assert metrics.compute([login(140.0, ATTACKER)], truth)["intruder_locked_out"] is None


def test_a_legitimate_user_named_by_mistake_does_not_count_as_a_lockout():
    # The lock posture is about a real intruder: a flag on a legitimate source is not a true
    # positive, so it neither credits nor faults the lock.
    truth = [gt(100.0, "initial_access", host="ws2")]
    events = [guesser_named(101.0, USERS), login(140.0, USERS)]
    assert metrics.compute(events, truth)["intruder_locked_out"] is None


def probe(target, reachable):
    return {"ts": 1.0, "host": "vanguard", "type": "containment_probe", "target": target,
            "reachable": reachable}  # fmt: skip


def test_foothold_containment_is_the_fraction_of_targets_cut_off():
    truth = [gt(100.0, "initial_access", target="ws2")]
    # No probe ran: the firebreak is unmeasured here, not a zero.
    assert metrics.compute([], truth)["foothold_contained"] is None
    # The foothold still reaches everything (no enforcement): nothing is contained.
    both_open = [probe("db", True), probe("web", True)]
    assert metrics.compute(both_open, truth)["foothold_contained"] == 0.0
    # A treasure-side shield cuts the treasure but leaves the web host reachable.
    shield = [probe("db", False), probe("web", True)]
    assert metrics.compute(shield, truth)["foothold_contained"] == 0.5
    # Eviction at the foothold's own interface cuts it off from everything.
    evicted = [probe("db", False), probe("web", False)]
    assert metrics.compute(evicted, truth)["foothold_contained"] == 1.0


# --- scoring --------------------------------------------------------------------


def test_measure_score_interpolates_and_clamps():
    assert measure_score(1.0, best=1.0, worst=0.0) == 10.0
    assert measure_score(0.5, best=1.0, worst=0.0) == 5.0
    assert measure_score(30.5, best=1.0, worst=60.0) == 5.0  # lower is better
    assert measure_score(500.0, best=1.0, worst=60.0) == 0.0
    assert measure_score(None, best=1.0, worst=0.0) == 0.0


DOCTRINE = {
    "level_weights": {"recruit": 0.2, "veteran": 0.3, "ai_adversary": 0.5},
    "principles": [
        {
            "id": "le_ciel",
            "name": "Le Ciel",
            "phase": 0,
            "measures": [{"measure": "isolated_before_move", "best": 1.0, "worst": 0.0}],
        },
        {"id": "tromperie", "name": "Tromperie", "phase": 1},
    ],
}


def scenario(level, values):
    return {
        "level": level,
        "measures": ["isolated_before_move"],
        "runs": [{"isolated_before_move": v} for v in values],
    }


def results(level_runs):
    return {
        "scenarios": {f"S-{level}": scenario(level, values) for level, values in level_runs.items()}
    }


def test_unmeasured_principle_has_no_score():
    board = score(DOCTRINE, results({"recruit": [1.0]}))
    assert board["tromperie"]["score"] is None
    assert board["tromperie"]["coverage"] == "none"


def test_levels_are_weighted_and_renormalised():
    only_recruit = score(DOCTRINE, results({"recruit": [1.0, 0.0]}))["le_ciel"]
    assert only_recruit["score"] == 5.0
    assert only_recruit["levels"] == ["recruit"]
    both = score(DOCTRINE, results({"recruit": [1.0], "ai_adversary": [0.0]}))["le_ciel"]
    # 0.2 * 10 + 0.5 * 0, divided by 0.7
    assert both["score"] == pytest.approx(2.86, abs=0.01)


def test_regression_gate_blocks_a_drop_beyond_tolerance():
    before = {"le_ciel": {"score": 8.0}, "tromperie": {"score": None}}
    assert regressions({"le_ciel": {"score": 7.9}}, before, tolerance=0.25) == []
    assert regressions({"le_ciel": {"score": 7.5}}, before, tolerance=0.25) == [
        ("le_ciel", 8.0, 7.5)
    ]
    # A principle that was measured and no longer is counts as a regression.
    assert regressions({"le_ciel": {"score": None}}, before, tolerance=0.25) == [
        ("le_ciel", 8.0, None)
    ]


def test_weakest_reports_ties():
    board = {"a": {"score": 3.0}, "b": {"score": 3.0}, "c": {"score": 9.0}, "d": {"score": None}}
    assert sorted(weakest(board)) == ["a", "b"]


def test_report_lists_all_principles_and_refusal():
    now = results({"recruit": [0.0]})
    comparison = compare(DOCTRINE, now, results({"recruit": [1.0]}))
    report = render_report(score(DOCTRINE, now), {"label": "t"}, comparison, tolerance=0.25)
    assert "Le Ciel" in report and "Tromperie" in report
    assert "VERSION REFUSÉE" in report


# --- comparison with a baseline ------------------------------------------------------


def test_new_harder_scenarios_do_not_count_as_a_regression():
    baseline = {"scenarios": {"R": scenario("recruit", [1.0, 1.0])}}
    now = {"scenarios": {"R": scenario("recruit", [1.0, 1.0]), "V": scenario("veteran", [0.0])}}
    # On everything it measures, the new run looks worse...
    assert score(DOCTRINE, now)["le_ciel"]["score"] == 4.0
    # ...but on the shared scenario nothing dropped.
    comparison = compare(DOCTRINE, now, baseline)
    assert comparison["shared"] == ["R"] and comparison["new"] == ["V"]
    assert refused(comparison, 0.25) == ([], [])
    report = render_report(score(DOCTRINE, now), {"label": "t"}, comparison, 0.25)
    assert "Nouveaux scénarios, non comparés : V." in report
    assert "Version acceptée" in report


def test_a_drop_on_a_shared_scenario_is_still_refused():
    baseline = {"scenarios": {"R": scenario("recruit", [1.0])}}
    now = {"scenarios": {"R": scenario("recruit", [0.0]), "V": scenario("veteran", [1.0])}}
    dropped, removed = refused(compare(DOCTRINE, now, baseline), 0.25)
    assert dropped == [("le_ciel", 10.0, 0.0)] and removed == []


def test_removing_a_scenario_refuses_the_version():
    baseline = {"scenarios": {"R": scenario("recruit", [1.0]), "V": scenario("veteran", [0.0])}}
    now = {"scenarios": {"R": scenario("recruit", [1.0])}}
    assert refused(compare(DOCTRINE, now, baseline), 0.25) == ([], ["V"])


def test_a_baseline_with_no_shared_scenario_cannot_be_compared():
    with pytest.raises(ValueError, match="no scenario in common"):
        compare(DOCTRINE, results({"recruit": [1.0]}), results({"veteran": [1.0]}))


def detained_scenario(value):
    return {"level": "recruit", "measures": ["detained_s"], "runs": [{"detained_s": value}]}


def test_epuiser_is_lit_by_a_detained_run():
    # ARM-13, ADR-016: with the real doctrine, a run that held the attacker scores épuiser
    # from detained_s (best 10 s), and a run that held no one scores 0 — the none→trap jump.
    doctrine = yaml.safe_load((ROOT / "doctrine" / "principes.yaml").read_text(encoding="utf-8"))
    held = {"scenarios": {"RR5": detained_scenario(10.0)}}
    none = {"scenarios": {"RR5": detained_scenario(None)}}
    assert score(doctrine, held)["epuiser"]["score"] == 10.0
    assert score(doctrine, none)["epuiser"]["score"] == 0.0


def test_real_doctrine_file_has_19_principles_and_valid_measures():
    doctrine = yaml.safe_load((ROOT / "doctrine" / "principes.yaml").read_text(encoding="utf-8"))
    assert len(doctrine["principles"]) == 19
    assert len({p["id"] for p in doctrine["principles"]}) == 19
    assert sum(doctrine["level_weights"].values()) == pytest.approx(1.0)
    produced = set(metrics.compute([], [gt(0.0, "recon")]))
    for p in doctrine["principles"]:
        for m in p.get("measures", []):
            assert m["measure"] in produced, m


def test_scenarios_only_declare_measures_the_metrics_produce():
    scenarios = yaml.safe_load((ROOT / "bench" / "scenarios.yaml").read_text(encoding="utf-8"))
    produced = set(metrics.compute([], [gt(0.0, "recon")]))
    for s in scenarios["scenarios"]:
        assert set(s["measures"]) <= produced, s["id"]
        if "script" in s:
            assert (ROOT / "lab" / "attacker" / s["script"]).exists(), s["id"]
        else:
            assert s.get("driver") == "ai", s["id"]


def test_real_scenarios_only_declare_measures_the_metrics_produce():
    # The real-terrain scenarios (incl. RR5-tarpit's detained_s, ARM-13) must declare only
    # measures the metrics produce, and every hand-written attacker script must exist.
    scenarios = yaml.safe_load((ROOT / "bench" / "scenarios-real.yaml").read_text(encoding="utf-8"))
    produced = set(metrics.compute([], [gt(0.0, "recon")]))
    for s in scenarios["scenarios"]:
        assert set(s["measures"]) <= produced, s["id"]
        if "script" in s:
            assert (ROOT / "lab" / "real" / "attacker" / s["script"]).exists(), s["id"]
        else:
            assert s.get("driver") == "caldera", s["id"]


# --- world generation -------------------------------------------------------------


def test_world_is_reproducible_and_weak_account_is_guessable():
    assert make_world(7) == make_world(7)
    world = make_world(7)
    ws2_users = world["hosts"]["ws2"]["users"]
    assert any(
        u in wordlist("users.txt") and p in wordlist("passwords.txt") for u, p in ws2_users.items()
    )
    assert world["db"]["token"] in world["hosts"]["ws2"]["files"]["notes.txt"]


def test_leaked_credentials_are_the_runs_real_weak_account():
    world = make_world(11)
    args = scenario_args({"leak": "weak_account"}, world)
    host, user, password = args[1], args[3], args[5]
    assert args[0::2] == ["--host", "--user", "--password"]
    assert world["hosts"][host]["users"][user] == password
    assert scenario_args({"id": "R1-scan"}, world) == []


def test_decoys_are_placed_without_colliding_with_real_secrets():
    from bench.run import BAIT_FILE, BAIT_USER

    for seed in range(50):
        world = make_world(seed)
        for host in ("ws1", "ws2"):
            cfg = world["hosts"][host]
            assert cfg["decoy_users"] == [BAIT_USER]
            assert BAIT_USER not in cfg["users"]  # a bait name is never a real login
        # The fake token lives only in the bait file and the treasure's honeytoken list,
        # and is never the real token.
        fake = world["hosts"]["ws2"]["decoy_files"][BAIT_FILE].split("token:")[-1].strip()
        assert fake in world["db"]["decoy_tokens"]
        assert fake != world["db"]["token"]
