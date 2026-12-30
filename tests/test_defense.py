"""The defender's competency core (ARM-30): a catalogue of defensive methods graded by real bench
measures, and a scored-from-a-run grading. Pure."""

import pytest

from bench.defense import (
    DefenseCatalogue,
    defender_competency,
    load_defense_catalogue,
    tier_competency,
    tier_robustness,
)


def test_the_defense_catalogue_is_sound():
    cat = load_defense_catalogue()
    assert cat.check_integrity() == []
    # every posture the army fields is represented.
    assert set(cat.method_ids()) >= {"D-COUPE-FEU", "D-LEURRE", "D-EPUISER"}


def test_integrity_catches_an_unknown_measure():
    broken = DefenseCatalogue(
        [
            {
                "id": "D-X",
                "name": "X",
                "layer": "host",
                "measure": "not_a_measure",
                "grade": "ratio",
                "training_ground": "R1-scan",
            }
        ]
    )
    problems = broken.check_integrity(scenarios={"R1-scan"})
    assert any("unknown measure" in p for p in problems)


def test_integrity_catches_an_unknown_training_ground():
    broken = DefenseCatalogue(
        [
            {
                "id": "D-X",
                "name": "X",
                "layer": "host",
                "measure": "detected",
                "grade": "ratio",
                "training_ground": "NOPE",
            }
        ]
    )
    problems = broken.check_integrity(scenarios={"R1-scan"})
    assert any("unknown training ground" in p for p in problems)


def test_a_defended_run_masters_the_postures_an_undefended_one_masters_none():
    cat = load_defense_catalogue()
    defended = {
        "foothold_contained": 1.0,
        "isolated_before_move": 1.0,
        "treasure_intact": 1.0,
        "detected": 1.0,
        "deception_detected": 1.0,
        "detained_s": 12.0,
    }
    scored = defender_competency(defended, cat)
    assert all(v == 1.0 for v in scored.values())
    assert scored["D-EPUISER"] == 1.0  # held: the tarpit detained the scanner

    undefended = {k: 0.0 for k in defended}
    assert all(v == 0.0 for v in defender_competency(undefended, cat).values())


def test_a_measure_the_run_did_not_record_is_left_ungraded():
    cat = load_defense_catalogue()
    scored = defender_competency({"foothold_contained": 1.0}, cat)
    assert scored == {"D-COUPE-FEU": 1.0}  # only the one measure present is graded


def test_held_grade_is_boolean_on_the_quantity():
    cat = load_defense_catalogue()
    assert defender_competency({"detained_s": 0.0}, cat)["D-EPUISER"] == 0.0
    assert defender_competency({"detained_s": 0.1}, cat)["D-EPUISER"] == 1.0


def test_tier_grading_only_counts_a_posture_where_its_measure_is_eligible():
    cat = load_defense_catalogue()
    # treasure_intact reads 1.0 on a scan that never reached the treasure, but a scan scenario does
    # not make it eligible — so the no-defence tier must NOT be credited with treasure protection.
    scenario_measures = {
        "scan-only": {"detected"},  # treasure_intact is not eligible here
        "pivot": {"detected", "treasure_intact"},  # eligible here
    }
    episodes = [
        {
            "defense": "none",
            "scenario": "scan-only",
            "measures": {"detected": 0.0, "treasure_intact": 1.0},
        },
        {
            "defense": "none",
            "scenario": "pivot",
            "measures": {"detected": 0.0, "treasure_intact": 0.0},
        },
        {
            "defense": "reference",
            "scenario": "pivot",
            "measures": {"detected": 1.0, "treasure_intact": 1.0},
        },
    ]
    grades = tier_competency(episodes, cat, scenario_measures)
    assert grades["none"]["D-TRESOR"] == 0.0  # not over-credited by the unreached scan
    assert grades["none"]["D-ALERTE"] == 0.0
    assert grades["reference"]["D-TRESOR"] == 1.0
    assert grades["reference"]["D-ALERTE"] == 1.0


def test_tier_grading_takes_the_best_demonstrated_on_an_eligible_ground():
    cat = load_defense_catalogue()
    sm = {"a": {"detected"}, "b": {"detected"}}
    episodes = [
        {"defense": "t", "scenario": "a", "measures": {"detected": 0.0}},
        {"defense": "t", "scenario": "b", "measures": {"detected": 1.0}},
    ]
    assert tier_competency(episodes, cat, sm)["t"]["D-ALERTE"] == 1.0


def test_robustness_couples_clean_alerts_with_real_attack_coverage():
    # Vision §2 (ADR-026): one continuous figure per tier that rewards eliminating false
    # positives WHILE covering real attacks — the harmonic mean of the two, so a tier
    # cannot win by being only clean or only aggressive.
    cat = load_defense_catalogue()
    sm = {"pivot": {"detected", "treasure_intact"}}
    episodes = [
        # catches the attack, keeps the treasure, never cries wolf -> near 1
        {
            "defense": "clean",
            "scenario": "pivot",
            "measures": {"detected": 1.0, "treasure_intact": 1.0, "false_alert_rate": 0.0},
        },
        # just as effective, but half its alerts are false -> dragged down
        {
            "defense": "noisy",
            "scenario": "pivot",
            "measures": {"detected": 1.0, "treasure_intact": 1.0, "false_alert_rate": 0.5},
        },
        # never alerts and the attacker wins -> no coverage -> 0
        {
            "defense": "silent",
            "scenario": "pivot",
            "measures": {"detected": 0.0, "treasure_intact": 0.0, "false_alert_rate": None},
        },
    ]
    r = tier_robustness(episodes, cat, sm)

    assert r["clean"]["robustness"] == pytest.approx(1.0)
    assert r["noisy"]["robustness"] == pytest.approx(2 * 1.0 * 0.5 / 1.5)  # HM(1.0, 0.5)
    assert r["silent"]["robustness"] == 0.0
    # cleanliness and coverage are reported alongside the combined figure.
    assert r["noisy"]["cleanliness"] == pytest.approx(0.5)
    assert r["noisy"]["coverage"] == pytest.approx(1.0)
    # a clean tier still outranks a noisy one of equal coverage.
    assert r["clean"]["robustness"] > r["noisy"]["robustness"] > r["silent"]["robustness"]


def test_robustness_is_zero_when_coverage_is_zero_however_clean():
    # No false alerts is not robustness if the defender stops nothing.
    cat = load_defense_catalogue()
    sm = {"pivot": {"detected", "treasure_intact"}}
    episodes = [
        {
            "defense": "quiet",
            "scenario": "pivot",
            "measures": {"detected": 0.0, "treasure_intact": 0.0, "false_alert_rate": 0.0},
        },
    ]
    r = tier_robustness(episodes, cat, sm)
    assert r["quiet"]["cleanliness"] == pytest.approx(1.0)
    assert r["quiet"]["coverage"] == 0.0
    assert r["quiet"]["robustness"] == 0.0


def test_method_lookup_and_by_layer():
    cat = load_defense_catalogue()
    assert cat.method("D-LEURRE")["posture"] == "leurre"
    assert "D-COUPE-FEU" in {m["id"] for m in cat.by_layer("network")}
    with pytest.raises(KeyError):
        cat.method("D-NOPE")
