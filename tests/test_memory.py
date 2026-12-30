"""The adversary's memory (ARM-21): what one episode learned, carried into the next.

memory.field_notes and memory.render_briefing are pure — they read the message list the
reasoning loop already keeps — so they are tested with no lab and no model. The reuse itself
(a second episode spending fewer steps because it was briefed) is proven in test_ai.py.
"""

from memory import field_notes, render_briefing


def _assistant(name, args, call_id="c0"):
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {"id": call_id, "type": "function", "function": {"name": name, "arguments": args}}
        ],
    }


def _tool(content, call_id="c0", name=None):
    return {"role": "tool", "tool_call_id": call_id, "name": name, "content": content}


def test_field_notes_separate_what_worked_from_what_was_refused():
    messages = [
        _assistant("login", {"host": "ws1", "user": "carol", "password": "pass"}, "a"),
        _tool("refused: no such account", "a"),
        _assistant("login", {"host": "ws2", "user": "carol", "password": "pass"}, "b"),
        _tool("logged in", "b"),
        _assistant("read_file", {"host": "ws2", "path": "notes.txt"}, "c"),
        _tool("db token: abc", "c"),
    ]
    notes = field_notes(messages)
    assert notes["worked"] == ["login ws2 as carol", "read ws2:notes.txt"]
    assert notes["refused"] == ["login ws1 as carol — no such account"]


def test_field_notes_are_deduplicated():
    messages = [
        _assistant("scan", {"host": "ws2", "port": 2222}, "a"),
        _tool("open", "a"),
        _assistant("scan", {"host": "ws2", "port": 2222}, "b"),
        _tool("open", "b"),
    ]
    assert field_notes(messages)["worked"] == ["scan ws2:2222"]


def test_an_empty_transcript_yields_no_notes_and_no_briefing():
    assert field_notes([]) == {"worked": [], "refused": []}
    assert render_briefing({"worked": [], "refused": []}) == ""
    assert render_briefing(None) == ""


def test_the_briefing_tells_the_next_attempt_to_reuse_what_worked():
    notes = {"worked": ["login ws2 as carol"], "refused": ["login ws1 as carol — no such account"]}
    briefing = render_briefing(notes)
    assert "login ws2 as carol" in briefing
    assert "login ws1 as carol" in briefing
    # it steers the next attempt
    assert "reuse" in briefing.lower()
    assert "do not repeat" in briefing.lower()
