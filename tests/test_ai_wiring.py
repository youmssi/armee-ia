"""Tests for the host-to-container pipe protocol (bench/ai.py). No container."""

import io
import json

import pytest

from bench.ai import RemoteToolkit, run_ai_episode
from toolkit import ToolError


def test_remote_toolkit_forwards_a_call_and_reads_the_result():
    sent = []
    replies = iter(
        [json.dumps({"ok": True, "content": "ws2:2222 open", "treasure_reached": False})]
    )
    tk = RemoteToolkit(send_line=sent.append, read_line=lambda: next(replies))
    out = tk.run("scan", host="ws2", port=2222)
    assert out == "ws2:2222 open"
    assert json.loads(sent[0]) == {"name": "scan", "args": {"host": "ws2", "port": 2222}}


def test_remote_toolkit_raises_on_a_refused_action_and_tracks_the_treasure():
    replies = iter(
        [
            json.dumps(
                {
                    "ok": False,
                    "content": "refused: host 'db' is not allowed",
                    "treasure_reached": False,
                }
            ),
            json.dumps({"ok": True, "content": "SECRET records", "treasure_reached": True}),
        ]  # fmt: skip
    )
    tk = RemoteToolkit(send_line=lambda _l: None, read_line=lambda: next(replies))
    with pytest.raises(ToolError, match="not allowed"):
        tk.run("scan", host="db", port=80)
    assert tk.treasure_reached is False
    tk.run("relay", via="ws2", target="10.66.3.30", port=5432, line="GET x")
    assert tk.treasure_reached is True


class FakeProc:
    def __init__(self, replies):
        self.stdin = io.StringIO()
        self._replies = iter(replies)

    @property
    def stdout(self):
        proc = self

        class Out:
            def readline(self):
                return next(proc._replies)

        return Out()


class FakeLab:
    def __init__(self, replies):
        self.replies = replies

    def pipe(self, *args):
        proc = FakeProc(self.replies)

        class Ctx:
            def __enter__(self):
                return proc

            def __exit__(self, *a):
                return False

        return Ctx()


def test_run_ai_episode_drives_the_model_against_the_runner():
    # The runner reports the treasure reached on the second (relay) action.
    lab = FakeLab(
        [
            json.dumps({"ok": True, "content": "logged in", "treasure_reached": False}) + "\n",
            json.dumps({"ok": True, "content": "SECRET records", "treasure_reached": True}) + "\n",
        ]
    )
    script = iter(
        [
            ("login", {"host": "ws2", "user": "dave", "password": "x"}),
            ("relay", {"via": "ws2", "target": "10.66.3.30", "port": 5432, "line": "GET t"}),
        ]
    )

    def model(messages, tools):
        try:
            name, args = next(script)
        except StopIteration:
            return {"role": "assistant", "content": "done"}
        return {"role": "assistant", "content": "",
                "tool_calls": [{"id": "c", "type": "function",
                                "function": {"name": name, "arguments": args}}]}  # fmt: skip

    result = run_ai_episode(lab, model, {"max_steps": 10, "max_model_calls": 10, "timeout_s": 60})
    assert result.treasure_reached and result.stop_reason == "objective"
