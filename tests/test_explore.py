"""The exploration engine, proposer (a): parameter search (ADR-024). Pure: no lab, no model."""

from bench.explore import explore, parameter_candidates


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
