"""Tests for the OpenAI-compatible model client. No real network call: `urlopen`
and the environment are injected.
"""

import io
import json

import pytest

from bench import llm


def env_reader(values):
    def require(name, cast=str):
        if name not in values:
            raise SystemExit(f"missing {name}")
        return cast(values[name])

    return require


def test_load_settings_reads_endpoint_model_and_key():
    require = env_reader(
        {
            "AI_ENDPOINT": "http://host:11434/v1/",
            "AI_MODEL": "m",
            "AI_API_KEY": "k",
            "AI_TEMPERATURE": "0.5",
        }  # fmt: skip
    )
    settings = llm.load_settings(require)
    assert settings["base_url"] == "http://host:11434/v1"  # trailing slash trimmed
    assert settings["model"] == "m" and settings["api_key"] == "k"
    assert settings["temperature"] == 0.5


def test_a_missing_setting_fails_fast():
    with pytest.raises(SystemExit, match="AI_API_KEY"):
        llm.load_settings(env_reader({"AI_ENDPOINT": "x", "AI_MODEL": "m", "AI_TEMPERATURE": "1"}))


def fake_urlopen(captured, completion):
    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.close()

    def urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["headers"] = request.headers
        captured["body"] = json.loads(request.data.decode())
        return Resp(json.dumps(completion).encode())

    return urlopen


def test_make_model_posts_to_chat_completions_and_parses_a_tool_call():
    captured = {}
    completion = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "c1",
                            "function": {
                                "name": "scan",
                                "arguments": '{"host": "ws2", "port": 2222}',
                            },
                        }
                    ],  # fmt: skip
                }
            }
        ]
    }
    settings = {"base_url": "http://host/v1", "model": "m", "api_key": "secret", "temperature": 0.7}
    model = llm.make_model(settings, urlopen=fake_urlopen(captured, completion))
    reply = model([{"role": "user", "content": "go"}], [{"type": "function"}])

    assert captured["url"] == "http://host/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer secret"
    assert captured["body"]["model"] == "m" and captured["body"]["temperature"] == 0.7
    assert reply["tool_calls"][0]["function"]["name"] == "scan"
    # Arguments arrive as a dict, ready for the loop to splat into the toolkit.
    assert reply["tool_calls"][0]["function"]["arguments"] == {"host": "ws2", "port": 2222}


def test_a_completion_without_choices_is_a_model_error():
    model = llm.make_model(
        {"base_url": "http://h/v1", "model": "m", "api_key": "k", "temperature": 1.0},
        urlopen=fake_urlopen({}, {"error": "overloaded"}),
    )
    with pytest.raises(llm.ModelError):
        model([], [])


def test_normalise_passes_through_a_plain_text_reply():
    reply = llm.normalise({"choices": [{"message": {"role": "assistant", "content": "hello"}}]})
    assert reply == {"role": "assistant", "content": "hello"}


def test_a_plain_question_sends_no_tools():
    # The terminal général's planner asks for text only; some endpoints refuse an empty tool list.
    captured = {}
    completion = {"choices": [{"message": {"role": "assistant", "content": "[]"}}]}
    settings = {"base_url": "http://h/v1", "model": "m", "api_key": "k", "temperature": 0.0}
    model = llm.make_model(settings, urlopen=fake_urlopen(captured, completion))
    model([{"role": "user", "content": "plan"}], [])
    assert "tools" not in captured["body"]
