"""The defender's competency core (ARM-30): a catalogue of defensive methods graded by real bench
measures, and a scored-from-a-run grading. Pure."""

import pytest

from bench.defense import (
    DefenseCatalogue,
    defender_competency,
    load_defense_catalogue,
    tier_competency,
    tier_competency_detail,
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
    # every ratio posture is mastered; exhaustion is graded on how much time was stolen (ARM-65),
    # so a 12 s hold against a 10 s budget scores 12/22, not a flat 1.0.
    assert scored["D-EPUISER"] == pytest.approx(12 / 22)
    assert all(v == 1.0 for mid, v in scored.items() if mid != "D-EPUISER")

    undefended = {k: 0.0 for k in defended}
    assert all(v == 0.0 for v in defender_competency(undefended, cat).values())


def test_a_measure_the_run_did_not_record_is_left_ungraded():
    cat = load_defense_catalogue()
    scored = defender_competency({"foothold_contained": 1.0}, cat)
    assert scored == {"D-COUPE-FEU": 1.0}  # only the one measure present is graded


def test_scaled_grade_rewards_the_magnitude_of_the_hold():
    # ARM-65 ("distinguer des gains serrés"): exhaustion is graded on how much of the attacker's
    # time was stolen, not merely whether any was — a saturating curve at budget 10 s.
    cat = load_defense_catalogue()
    assert defender_competency({"detained_s": 0.0}, cat)["D-EPUISER"] == 0.0
    assert defender_competency({"detained_s": 10.0}, cat)["D-EPUISER"] == pytest.approx(0.5)
    assert defender_competency({"detained_s": 30.0}, cat)["D-EPUISER"] == pytest.approx(0.75)
    # a longer hold scores strictly higher than a shorter one: close gains are distinguished.
    short = defender_competency({"detained_s": 4.0}, cat)["D-EPUISER"]
    long = defender_competency({"detained_s": 12.0}, cat)["D-EPUISER"]
    assert long > short > 0.0


def test_decay_grade_rewards_the_speed_of_the_response():
    # ARM-67 ("distinguer des gains serrés" on the time axis): the speed posture is graded on how
    # FAST the isolation came — a decaying curve, budget/(value+budget), 1.0 at an instant and 0.5
    # at the budget (5 s), so a quicker isolation always scores strictly higher.
    cat = load_defense_catalogue()
    assert defender_competency({"isolation_time_s": 0.0}, cat)["D-VITESSE"] == pytest.approx(1.0)
    assert defender_competency({"isolation_time_s": 5.0}, cat)["D-VITESSE"] == pytest.approx(0.5)
    assert defender_competency({"isolation_time_s": 15.0}, cat)["D-VITESSE"] == pytest.approx(0.25)
    # a faster isolation scores strictly higher than a slower one.
    fast = defender_competency({"isolation_time_s": 0.5}, cat)["D-VITESSE"]
    slow = defender_competency({"isolation_time_s": 50.0}, cat)["D-VITESSE"]
    assert fast > slow > 0.0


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


def test_tier_grading_takes_the_worst_demonstrated_on_an_eligible_ground():
    # ARM-68: a tier's proficiency on a posture is its WORST showing across the grounds that test
    # it, not its best — a posture is mastered only if it holds on every ground. A tier that detects
    # on one scenario but is blind on another has not mastered detection.
    cat = load_defense_catalogue()
    sm = {"a": {"detected"}, "b": {"detected"}}
    episodes = [
        {"defense": "t", "scenario": "a", "measures": {"detected": 0.0}},
        {"defense": "t", "scenario": "b", "measures": {"detected": 1.0}},
    ]
    assert tier_competency(episodes, cat, sm)["t"]["D-ALERTE"] == 0.0


def test_a_defeat_on_a_harder_ground_costs_less_than_the_same_defeat_on_an_easy_one():
    # ARM-70: worst-case is weighted by ground difficulty. A tier that holds the easy ground but is
    # beaten on a harder one has its hard defeat partly forgiven (being beaten by a sophisticated
    # adversary is understandable); a tier beaten on the easy ground is not forgiven. A missing
    # level defaults to recruit, so earlier runs are unaffected.
    cat = load_defense_catalogue()
    sm = {"easy": {"detected"}, "hard": {"detected"}}
    proven = [
        {"defense": "t", "scenario": "easy", "level": "recruit", "measures": {"detected": 1.0}},
        {"defense": "t", "scenario": "hard", "level": "veteran", "measures": {"detected": 0.0}},
    ]
    weak = [
        {"defense": "t", "scenario": "easy", "level": "recruit", "measures": {"detected": 0.0}},
        {"defense": "t", "scenario": "hard", "level": "veteran", "measures": {"detected": 1.0}},
    ]
    assert 0.0 < tier_competency(proven, cat, sm)["t"]["D-ALERTE"] < 1.0
    assert tier_competency(weak, cat, sm)["t"]["D-ALERTE"] == 0.0


def test_a_capability_never_shown_is_a_structural_gap_difficulty_does_not_forgive():
    # ARM-70: difficulty forgives a defeat, not an absence. A tier that scores zero on every ground
    # it faced — even a hard one — never demonstrated the capability, so it stays at zero: a tier
    # with no beacon sensor is not credited for merely having faced a sophisticated adversary.
    cat = load_defense_catalogue()
    sm = {"hard": {"detected"}}
    never = [
        {"defense": "t", "scenario": "hard", "level": "ai_adversary", "measures": {"detected": 0.0}}
    ]
    assert tier_competency(never, cat, sm)["t"]["D-ALERTE"] == 0.0


def test_the_worst_case_detail_names_the_decisive_ground_and_the_kind_of_shortfall():
    # ARM-71: the console needs to explain each worst-case score. The detail names the ground that
    # set it, that ground's level, and whether it is a structural gap (never demonstrated) or a
    # hard-fought defeat — so a reader can tell "no capability" from "beaten on a hard ground".
    cat = load_defense_catalogue()
    sm = {"easy": {"detected"}, "hard": {"detected"}}
    beaten = [
        {"defense": "t", "scenario": "easy", "level": "recruit", "measures": {"detected": 1.0}},
        {"defense": "t", "scenario": "hard", "level": "veteran", "measures": {"detected": 0.0}},
    ]
    d = tier_competency_detail(beaten, cat, sm)["t"]["D-ALERTE"]
    assert d["ground"] == "hard" and d["level"] == "veteran" and d["structural"] is False
    assert 0.0 < d["score"] < 1.0
    absent = [
        {"defense": "t", "scenario": "hard", "level": "ai_adversary", "measures": {"detected": 0.0}}
    ]
    g = tier_competency_detail(absent, cat, sm)["t"]["D-ALERTE"]
    assert g["structural"] is True and g["score"] == 0.0 and g["ground"] == "hard"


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

    # coverage is breadth over the whole catalogue (ARM-63): these tiers field two of the
    # army's postures, so neither saturates however effective it is on those two.
    cov = 2 / len(cat.methods())
    assert r["clean"]["robustness"] == pytest.approx(2 * 1.0 * cov / (1.0 + cov))  # HM(1.0, cov)
    assert r["noisy"]["robustness"] == pytest.approx(2 * 0.5 * cov / (0.5 + cov))  # HM(0.5, cov)
    assert r["silent"]["robustness"] == 0.0
    # cleanliness and coverage are reported alongside the combined figure.
    assert r["noisy"]["cleanliness"] == pytest.approx(0.5)
    assert r["noisy"]["coverage"] == pytest.approx(cov)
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


def test_coverage_is_breadth_over_the_whole_catalogue():
    # Vision §2 (ARM-63): coverage is postures mastered / ALL the army's postures, so a tier
    # that fields a narrow slice scores lower, and only one that handles every posture reaches
    # 1.0 — leaving reference and vanguard distinct, sub-1.0, with natural room to grow.
    cat = load_defense_catalogue()
    total = len(cat.methods())
    all_measures = {m["measure"] for m in cat.methods()}
    # Use a ground every grounds-restricted posture accepts (ARM-67), so one run can demonstrate the
    # whole catalogue; falls back to a bare id when nothing is restricted.
    restricted = [set(m["grounds"]) for m in cat.methods() if m.get("grounds")]
    ground_id = next(iter(set.intersection(*restricted))) if restricted else "ground"
    sm = {ground_id: all_measures}
    broad = {
        "defense": "broad",
        "scenario": ground_id,
        # every posture of the catalogue, demonstrated and clean; the exhaustion hold is huge so its
        # saturating grade (ARM-65) sits at ~1.0, and the isolation is instant so the decaying speed
        # grade (ARM-67) sits at 1.0 — breadth can approach full.
        "measures": {
            **{m: 1.0 for m in all_measures},
            "detained_s": 1e6,
            "isolation_time_s": 0.0,
            "false_alert_rate": 0.0,
        },
    }
    narrow = {
        "defense": "narrow",
        "scenario": ground_id,
        "measures": {"detected": 1.0, "treasure_intact": 1.0, "false_alert_rate": 0.0},
    }
    r = tier_robustness([broad, narrow], cat, sm)

    # a tier that fields every posture saturates coverage; a two-posture tier does not.
    assert r["broad"]["coverage"] == pytest.approx(1.0, abs=1e-3)
    assert r["narrow"]["coverage"] == pytest.approx(2 / total)
    assert r["broad"]["coverage"] > r["narrow"]["coverage"]
    # full breadth AND perfectly clean is the only route to robustness 1.0.
    assert r["broad"]["robustness"] == pytest.approx(1.0, abs=1e-3)
    assert r["narrow"]["robustness"] < 1.0


def test_method_lookup_and_by_layer():
    cat = load_defense_catalogue()
    assert cat.method("D-LEURRE")["posture"] == "leurre"
    assert "D-COUPE-FEU" in {m["id"] for m in cat.by_layer("network")}
    with pytest.raises(KeyError):
        cat.method("D-NOPE")
