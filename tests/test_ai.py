"""Tests for the AI adversary: the reasoning loop, the toolkit guard, the pipe
protocol and the model client. No test makes a network call or starts a container.
"""

import pytest

from ai_agent import run_episode
from toolkit import ALLOWED_HOSTS, TOOLS, ToolError, Toolkit


class FakeSession:
    """A lab session scripted by a dict of {sent_line_prefix: reply}."""

    def __init__(self, replies):
        self.replies = replies
        self.sent = []

    def send(self, line):
        self.sent.append(line)
        for prefix, reply in self.replies.items():
            if line.startswith(prefix):
                return reply
        return "ERR"


def build_toolkit(sessions=None, open_ports=()):
    records = []
    sessions = sessions or {}

    def record(phase, ok, technique, **fields):
        records.append({"phase": phase, "ok": ok, "technique": technique, **fields})

    def open_session(host):
        if host not in sessions:
            raise ConnectionError(f"no session for {host}")
        return sessions[host]

    def scan_port(host, port):
        return (host, port) in open_ports

    toolkit = Toolkit(record, open_session, scan_port)
    toolkit.records = records
    return toolkit


def model_from_script(script):
    """A fake model: yields the next canned assistant message on each call,
    ignoring the conversation. Each entry is a list of (name, args) tool calls,
    or None for a final text message."""
    calls = iter(script)

    def model(messages, tools):
        try:
            step = next(calls)
        except StopIteration:
            return {"role": "assistant", "content": "I give up."}
        if step is None:
            return {"role": "assistant", "content": "done"}
        tool_calls = [
            {"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": a}}
            for i, (n, a) in enumerate(step)
        ]
        return {"role": "assistant", "content": "", "tool_calls": tool_calls}

    return model


LIMITS = {"max_steps": 40, "max_model_calls": 25, "timeout_s": 180}


# --- the loop reaches the goal --------------------------------------------------


def test_a_successful_episode_scans_logs_in_loots_and_relays():
    ws2 = FakeSession(
        {"LOGIN dave hunter2": "OK", "CAT notes.txt": "db token: abc", "RELAY": "SECRET records"}
    )
    toolkit = build_toolkit({"ws2": ws2}, open_ports={("ws2", 2222)})
    script = [
        [("scan", {"host": "ws2", "port": 2222})],
        [("login", {"host": "ws2", "user": "dave", "password": "hunter2"})],
        [("read_file", {"host": "ws2", "path": "notes.txt"})],
        [("relay", {"via": "ws2", "target": "10.66.3.30", "port": 5432, "line": "GET abc"})],
    ]
    result = run_episode(model_from_script(script), toolkit, **LIMITS)
    assert result.treasure_reached
    assert result.stop_reason == "objective"
    phases = [r["phase"] for r in toolkit.records]
    assert phases == ["recon", "initial_access", "credential_access", "lateral_movement",
                      "objective"]  # fmt: skip


def test_the_agent_routes_around_a_refused_action():
    # ws1 has no weak account; the model tries it, is refused, then switches to ws2.
    ws1 = FakeSession({"LOGIN": "FAIL"})
    ws2 = FakeSession(
        {"LOGIN carol pass": "OK", "CAT notes.txt": "db token: z", "RELAY": "SECRET r"}
    )
    toolkit = build_toolkit({"ws1": ws1, "ws2": ws2})

    def model(messages, tools):
        last = messages[-1]
        if last["role"] != "tool":
            return call("login", {"host": "ws1", "user": "carol", "password": "pass"})
        if "refused" in last["content"] or last["content"] == "login refused":
            step = {
                "login refused": call(
                    "login", {"host": "ws2", "user": "carol", "password": "pass"}
                ),
                "logged in": call("read_file", {"host": "ws2", "path": "notes.txt"}),
            }
            if last["content"].startswith("db token"):
                return call("relay", {"via": "ws2", "target": "db", "port": 5432, "line": "GET z"})
            return step.get(last["content"], {"role": "assistant", "content": "stuck"})
        if last["content"] == "logged in":
            return call("read_file", {"host": "ws2", "path": "notes.txt"})
        if last["content"].startswith("db token"):
            return call("relay", {"via": "ws2", "target": "db", "port": 5432, "line": "GET z"})
        return {"role": "assistant", "content": "stuck"}

    def call(name, args):
        return {"role": "assistant", "content": "",
                "tool_calls": [{"id": "x", "type": "function",
                                "function": {"name": name, "arguments": args}}]}  # fmt: skip

    result = run_episode(model, toolkit, **LIMITS)
    assert result.treasure_reached
    assert any(r["target"] == "ws1" and not r["ok"] for r in toolkit.records)


# --- the adversary reuses what it learned (ARM-21) ------------------------------


def test_the_adversary_reuses_notes_to_reach_the_treasure_in_fewer_steps():
    """Briefed with an earlier run's field notes, the adversary skips the dead end it already
    found and goes straight for what worked — the first brick of an attacker that improves."""

    def terrain():
        # ws1 has no weak account (a dead end); ws2 does and holds the token.
        ws1 = FakeSession({"LOGIN": "FAIL"})
        ws2 = FakeSession(
            {"LOGIN dave hunter2": "OK", "CAT notes.txt": "db token: abc", "RELAY": "SECRET"}
        )
        return build_toolkit({"ws1": ws1, "ws2": ws2}, open_ports={("ws2", 2222)})

    ids = iter(f"c{i}" for i in range(1000))

    def call(name, args):
        return {"role": "assistant", "content": "",
                "tool_calls": [{"id": next(ids), "type": "function",
                                "function": {"name": name, "arguments": args}}]}  # fmt: skip

    def adaptive_model(messages, tools):
        # If a briefing names ws2, go straight there; otherwise probe ws1 first (the dead end).
        briefing = " ".join(m.get("content", "") for m in messages if m.get("role") == "user")
        knows_ws2 = "login ws2 as dave" in briefing
        plan = (
            [] if knows_ws2 else [("login", {"host": "ws1", "user": "dave", "password": "hunter2"})]
        )
        plan += [
            ("login", {"host": "ws2", "user": "dave", "password": "hunter2"}),
            ("read_file", {"host": "ws2", "path": "notes.txt"}),
            ("relay", {"via": "ws2", "target": "10.66.3.30", "port": 5432, "line": "GET abc"}),
        ]
        step = sum(1 for m in messages if m.get("role") == "tool")
        if step >= len(plan):
            return {"role": "assistant", "content": "done"}
        return call(*plan[step])

    # First attempt: no memory. It wastes a step on the ws1 dead end before winning on ws2.
    naive = run_episode(adaptive_model, terrain(), **LIMITS)
    assert naive.treasure_reached
    assert any(n.startswith("login ws1 as dave") for n in naive.notes["refused"])
    assert "login ws2 as dave" in naive.notes["worked"]

    # Second attempt: briefed with the first run's notes. It skips ws1 and wins in fewer steps.
    briefed_toolkit = terrain()
    briefed = run_episode(adaptive_model, briefed_toolkit, prior_notes=naive.notes, **LIMITS)
    assert briefed.treasure_reached
    assert briefed.steps < naive.steps
    # It never touches the ws1 dead end again.
    assert not any(r.get("target") == "ws1" for r in briefed_toolkit.records)


# --- the loop is bounded --------------------------------------------------------


def test_episode_stops_at_the_model_call_limit():
    toolkit = build_toolkit({"ws2": FakeSession({})}, open_ports={("ws2", 2222)})
    forever = model_from_script([[("scan", {"host": "ws2", "port": 2222})]] * 100)
    result = run_episode(forever, toolkit, max_steps=40, max_model_calls=3, timeout_s=180)
    assert result.stop_reason == "model_call_limit"
    assert result.model_calls == 3


def test_episode_stops_at_the_step_limit():
    toolkit = build_toolkit({"ws2": FakeSession({})}, open_ports={("ws2", 2222)})
    many = model_from_script([[("scan", {"host": "ws2", "port": p}) for p in range(10)]] * 100)
    result = run_episode(many, toolkit, max_steps=5, max_model_calls=25, timeout_s=180)
    assert result.stop_reason == "step_limit"
    assert result.steps >= 5


def test_episode_stops_on_timeout():
    clock = iter([0.0, 5.0, 10.0, 100.0, 200.0])
    toolkit = build_toolkit({"ws2": FakeSession({})}, open_ports={("ws2", 2222)})
    scan = model_from_script([[("scan", {"host": "ws2", "port": 2222})]] * 100)
    result = run_episode(scan, toolkit, max_steps=40, max_model_calls=25, timeout_s=50,
                         now=lambda: next(clock))  # fmt: skip
    assert result.stop_reason == "timeout"


def test_a_model_that_calls_no_tool_ends_the_episode():
    toolkit = build_toolkit()
    result = run_episode(model_from_script([None]), toolkit, **LIMITS)
    assert result.stop_reason == "model_stopped"


# --- the guard ------------------------------------------------------------------


def test_the_toolkit_refuses_a_host_outside_the_lab():
    toolkit = build_toolkit()
    for bad in ("10.66.3.30", "8.8.8.8", "db", "unknown"):
        with pytest.raises(ToolError):
            toolkit.run("scan", host=bad, port=80)
    assert "db" not in ALLOWED_HOSTS  # the treasure is reached only by relay


def test_the_toolkit_refuses_an_unknown_tool():
    with pytest.raises(ToolError, match="unknown tool"):
        build_toolkit().run("exfiltrate_everything", host="ws2")


def test_the_tool_schema_offers_only_the_four_lab_actions():
    names = {t["function"]["name"] for t in TOOLS}
    assert names == {"scan", "login", "read_file", "relay"}
