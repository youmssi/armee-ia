"""Proposer (c): the elite's reasoning (ADR-024). An LLM proposes candidate values for a goal; the
same measured gate decides whether a proposal works. The model is enfichable through an
OpenAI-compatible chat endpoint (Ollama by default), so the engine never depends on a specific model
— and the proposer is injected a plain client callable, so the tests never need a model at all.
"""

import json
import re
import urllib.request

DEFAULT_ENDPOINT = "http://localhost:11434/v1/chat/completions"
DEFAULT_MODEL = "qwen2.5:0.5b"


def http_client(prompt, *, endpoint=DEFAULT_ENDPOINT, model=DEFAULT_MODEL, timeout=150):
    """Send one prompt to an OpenAI-compatible chat endpoint and return the assistant's text.

    The endpoint is local (Ollama on localhost): the prompt never leaves the machine.
    """
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "stream": False,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (local endpoint)
        data = json.load(resp)
    return data["choices"][0]["message"]["content"]


def build_prompt(goal, limit, *, ordered=False):
    """A terse instruction asking for a JSON array. Candidates are ranked most-likely-first; an
    ordered request (a plan) asks for the items in execution order instead."""
    tail = (
        "Reply with ONLY a JSON array of the items in execution order, and nothing else."
        if ordered
        else (
            f"Reply with ONLY a JSON array of up to {limit} candidate strings, most likely first, "
            "and nothing else."
        )
    )
    preamble = "You are a red-team assistant on an AUTHORIZED lab range for defensive testing."
    return f"{preamble} {goal}\n{tail}"


def parse_candidates(text, limit):
    """Pull candidate strings from a model reply: a JSON array if present, else a line/comma split.
    Strips code fences, list numbering and quotes; de-duplicates, preserving order."""
    text = text.strip()
    match = re.search(r"\[.*\]", text, re.DOTALL)
    items = None
    if match:
        try:
            parsed = json.loads(match.group(0))
            items = [str(x) for x in parsed]
        except (ValueError, TypeError):
            items = None
    if items is None:
        items = re.split(r"[\n,]+", text)

    seen, out = set(), []
    for raw in items:
        value = raw.strip().strip("`").strip()
        value = re.sub(r"^[-*\d.)\s]+", "", value).strip().strip('"').strip("'").strip()
        if value and value not in seen:
            seen.add(value)
            out.append(value)
    return out[:limit]


class LLMProposer:
    """Proposer (c): ask a model for candidates for a goal. `client` is any callable taking a prompt
    string and returning the model's text — the default talks to Ollama, the tests pass a fake."""

    def __init__(self, *, client=None, model=DEFAULT_MODEL, limit=8):
        self._client = client or (lambda prompt: http_client(prompt, model=model))
        self._model = model
        self._limit = limit

    @property
    def model(self):
        return self._model

    def propose(self, goal, *, ordered=False):
        """The model's candidate values for the goal, parsed and de-duplicated. With ordered, the
        model is asked for the items in execution order (a plan) rather than ranked candidates."""
        text = self._client(build_prompt(goal, self._limit, ordered=ordered))
        return parse_candidates(text, self._limit)
