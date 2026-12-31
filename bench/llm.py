"""A thin client for any OpenAI-compatible chat-completions endpoint (stdlib only).

Runs on the bench host, which is the one place allowed to reach the model; the lab
networks stay internal. The endpoint, model and key come from the environment, so
a hosted provider and a local server (Ollama, vLLM) are the same code.

`chat(messages, tools)` returns the assistant message in the shape the agent loop
expects: `tool_calls` with `function.name` and `function.arguments` already parsed
to a dict.
"""

import json
import urllib.request


class ModelError(RuntimeError):
    pass


def load_settings(require):
    """Read the AI-adversary settings; `require` fails fast on a missing one."""
    return {
        "base_url": require("AI_ENDPOINT").rstrip("/"),
        "model": require("AI_MODEL"),
        "api_key": require("AI_API_KEY"),
        "temperature": require("AI_TEMPERATURE", float),
    }


def make_model(settings, timeout_s=60.0, urlopen=urllib.request.urlopen):
    """Return a `model(messages, tools)` callable bound to these settings."""

    def model(messages, tools):
        payload = json.dumps(
            {
                "model": settings["model"],
                "messages": messages,
                # A plain question (the terminal général's planner) sends no tools at all.
                **({"tools": tools} if tools else {}),
                "temperature": settings["temperature"],
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{settings['base_url']}/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {settings['api_key']}",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=timeout_s) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (OSError, ValueError) as exc:
            raise ModelError(f"model request failed: {exc}") from exc
        return normalise(body)

    return model


def normalise(body):
    """Turn one completion into the loop's message shape, parsing tool arguments."""
    try:
        message = body["choices"][0]["message"]
    except (KeyError, IndexError) as exc:
        raise ModelError(f"unexpected completion: {body}") from exc

    calls = []
    for call in message.get("tool_calls") or []:
        raw = call["function"].get("arguments") or "{}"
        try:
            args = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError as exc:
            raise ModelError(f"tool arguments are not JSON: {raw!r}") from exc
        calls.append(
            {
                "id": call.get("id", ""),
                "type": "function",
                "function": {"name": call["function"]["name"], "arguments": args},
            }  # fmt: skip
        )
    return {
        "role": "assistant",
        "content": message.get("content") or "",
        **({"tool_calls": calls} if calls else {}),
    }
