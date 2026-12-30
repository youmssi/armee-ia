"""The exploration engine, proposers (a) parameter search and (b) plan search (ADR-024).
Pure: no lab, no model."""

from bench.catalogue import load_catalogue
from bench.explore import (
    explore,
    explore_plans,
    parameter_candidates,
    plan_reaches,
    required_methods,
)


def test_parameter_candidates_enumerate_the_space_bounded():
    space = {"user": ["dave", "carol"], "password": ["x", "y", "z"]}
    cands = list(parameter_candidates(space))
    assert len(cands) == 6
    assert {"user": "dave", "password": "y"} in cands
    assert len(list(parameter_candidates(space, limit=2))) == 2


def _password_terrain(secret):
    """A terrain where a login works only with the secret password (deterministic across seeds)."""

    def evaluate(candidate, seed):
        return 1.0 if candidate.get("password") == secret else 0.0

    return evaluate


def test_the_search_discovers_the_working_tactic_and_the_gate_promotes_it():
    space = {"user": ["dave"], "password": ["letmein", "hunter2", "000000"]}
    result = explore(space, _password_terrain("hunter2"))
    assert result["best"] == {"user": "dave", "password": "hunter2"}
    assert result["explore_score"] == 1.0
    assert result["validation"]["seeds"] == 3  # measured across the validate seeds
    assert result["promoted"]  # reproducible across seeds -> promoted


def test_a_space_with_no_working_tactic_is_not_promoted():
    space = {"user": ["dave"], "password": ["letmein", "000000"]}
    result = explore(space, _password_terrain("hunter2"))
    assert result["explore_score"] == 0.0
    assert not result["promoted"]  # nothing worked -> the gate refuses it


def test_the_memory_prior_skips_candidates_already_known_to_fail():
    space = {"user": ["dave"], "password": ["letmein", "hunter2"]}
    # "letmein" was refused on an earlier attempt: avoid re-trying it.
    refused = [{"user": "dave", "password": "letmein"}]
    result = explore(space, _password_terrain("hunter2"), avoid=refused)
    assert result["tried"] == 1  # only the un-refused candidate was evaluated
    assert result["best"] == {"user": "dave", "password": "hunter2"}
    assert result["promoted"]


# --- proposer (b): plan search --------------------------------------------------


def test_required_methods_pulls_in_the_prerequisites():
    cat = load_catalogue()
    # Reading the database records (T1213) needs the proxy and the stolen credentials first.
    assert required_methods(cat, "T1213") == {"T1213", "T1090.001", "T1552.001"}


def test_a_plan_reaches_the_goal_only_when_it_respects_prerequisites():
    cat = load_catalogue()
    # loot and pivot before exfiltration: valid.
    assert plan_reaches(cat, ["T1552.001", "T1090.001", "T1213"], "T1213")
    # exfiltration first, before its prerequisites: the chain breaks.
    assert not plan_reaches(cat, ["T1213", "T1090.001", "T1552.001"], "T1213")


def test_plan_search_discovers_a_working_chain_and_the_gate_promotes_it():
    cat = load_catalogue()

    def evaluate(plan, seed):
        return 1.0 if plan_reaches(cat, plan, "T1213") else 0.0

    result = explore_plans(cat, "T1213", evaluate)
    assert result["best"][-1] == "T1213"  # the discovered chain ends at the objective
    assert plan_reaches(cat, result["best"], "T1213")
    assert result["promoted"]  # reproducible across seeds


def test_plan_search_refuses_when_no_ordering_reaches_an_impossible_goal():
    cat = load_catalogue()

    def evaluate(plan, seed):
        return 0.0  # nothing ever reaches the goal on this terrain

    result = explore_plans(cat, "T1213", evaluate)
    assert not result["promoted"]
