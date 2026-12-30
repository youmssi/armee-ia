"""Proposer (c): the elite's LLM reasoning (ADR-024). The proposer is driven by an injected client,
so these tests never need a model — only the parsing and the plumbing are exercised. Pure."""

from bench.proposer_llm import LLMProposer, build_prompt, parse_candidates


def test_parse_a_plain_json_array():
    assert parse_candidates('["letmein", "hunter2", "root"]', 8) == ["letmein", "hunter2", "root"]


def test_parse_a_fenced_json_array_with_prose():
    text = 'Sure! Here are my guesses:\n```json\n["hunter2", "admin"]\n```\nGood luck.'
    assert parse_candidates(text, 8) == ["hunter2", "admin"]


def test_parse_a_numbered_list_when_there_is_no_json():
    text = "1. letmein\n2. hunter2\n3. root"
    assert parse_candidates(text, 8) == ["letmein", "hunter2", "root"]


def test_parse_dedupes_and_honours_the_limit():
    assert parse_candidates('["a", "a", "b", "c", "d"]', 2) == ["a", "b"]


def test_build_prompt_states_the_goal_and_the_limit():
    prompt = build_prompt("Guess the password for dave.", 5)
    assert "Guess the password for dave." in prompt
    assert "up to 5" in prompt


def test_the_proposer_uses_the_injected_client():
    seen = {}

    def client(prompt):
        seen["prompt"] = prompt
        return '["letmein", "hunter2"]'

    proposer = LLMProposer(client=client, limit=4)
    assert proposer.propose("Guess the password.") == ["letmein", "hunter2"]
    assert "Guess the password." in seen["prompt"]
