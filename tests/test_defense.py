"""The defender's competency core (ARM-30): a catalogue of defensive methods graded by real bench
measures, and a scored-from-a-run grading. Pure."""

import pytest

from bench.defense import (
    DefenseCatalogue,
    defender_competency,
    load_defense_catalogue,
)


def test_the_defense_catalogue_is_sound():
    cat = load_defense_catalogue()
    assert cat.check_integrity() == []
    # every posture the army fields is represented.
    assert set(cat.method_ids()) >= {"D-COUPE-FEU", "D-LEURRE", "D-EPUISER"}


def test_integrity_catches_an_unknown_measure():
    broken = DefenseCatalogue(
        [{"id": "D-X", "name": "X", "layer": "host", "measure": "not_a_measure",
          "grade": "ratio", "training_ground": "R1-scan"}]
    )
    problems = broken.check_integrity(scenarios={"R1-scan"})
    assert any("unknown measure" in p for p in problems)


def test_integrity_catches_an_unknown_training_ground():
    broken = DefenseCatalogue(
        [{"id": "D-X", "name": "X", "layer": "host", "measure": "detected",
          "grade": "ratio", "training_ground": "NOPE"}]
    )
    problems = broken.check_integrity(scenarios={"R1-scan"})
    assert any("unknown training ground" in p for p in problems)


def test_a_defended_run_masters_the_postures_an_undefended_one_masters_none():
    cat = load_defense_catalogue()
    defended = {"foothold_contained": 1.0, "isolated_before_move": 1.0, "treasure_intact": 1.0,
                "detected": 1.0, "deception_detected": 1.0, "detained_s": 12.0}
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


def test_method_lookup_and_by_layer():
    cat = load_defense_catalogue()
    assert cat.method("D-LEURRE")["posture"] == "leurre"
    assert "D-COUPE-FEU" in {m["id"] for m in cat.by_layer("network")}
    with pytest.raises(KeyError):
        cat.method("D-NOPE")
