"""Closing the loop (ADR-024): a unit discovers and trains the competencies it lacks. Pure."""

from bench.campaign import run_campaign
from bench.catalogue import load_catalogue
from bench.competency import CompetencySheet


def test_a_unit_closes_its_gap_by_discovering_and_training_the_chain():
    cat = load_catalogue()
    # A soldier masters only the baseline, not the pivot/loot/exfil the objective needs.
    soldat = CompetencySheet("soldat", {"T1046": 1.0, "T1110": 1.0})
    result = run_campaign("T1213", soldat, cat)
    assert set(result["gaps_before"]) == {"T1090.001", "T1552.001", "T1213"}
    assert result["promoted"]  # the exploration validated the chain
    assert result["covered"]  # the soldier now covers the whole objective itself
    assert soldat.masters("T1213") and soldat.masters("T1090.001")


def test_a_unit_that_already_masters_the_objective_has_no_gap():
    cat = load_catalogue()
    elite = CompetencySheet(
        "elite",
        {"T1090.001": 1.0, "T1552.001": 1.0, "T1213": 1.0},
    )
    result = run_campaign("T1213", elite, cat)
    assert result["gaps_before"] == []
    assert result["covered"]


def test_the_campaign_trains_every_method_the_objective_requires():
    cat = load_catalogue()
    recrue = CompetencySheet("recrue")  # masters nothing
    result = run_campaign("T1213", recrue, cat)
    assert set(result["trained"]) == {"T1090.001", "T1552.001", "T1213"}
    assert result["covered"]


def test_a_valid_elite_plan_closes_the_gap_without_searching():
    cat = load_catalogue()
    recrue = CompetencySheet("recrue")
    # the elite reasoned out a valid ordering (prerequisites before the objective)
    plan = ["T1552.001", "T1090.001", "T1213"]
    result = run_campaign("T1213", recrue, cat, plan=plan)
    assert result["source"] == "elite"
    assert result["promoted"] and result["covered"]
    assert set(result["trained"]) == {"T1090.001", "T1552.001", "T1213"}


def test_an_invalid_elite_plan_is_refused_and_trains_nothing():
    cat = load_catalogue()
    recrue = CompetencySheet("recrue")
    # objective before its prerequisites: the gate must refuse it
    plan = ["T1213", "T1552.001", "T1090.001"]
    result = run_campaign("T1213", recrue, cat, plan=plan)
    assert result["source"] == "elite"
    assert not result["promoted"]
    assert result["trained"] == []
    assert not result["covered"]
