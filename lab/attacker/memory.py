"""The adversary's memory: what one episode learned, carried into the next (ARM-21).

A field note is distilled from an episode's transcript — which actions worked and which were
refused — so a later attempt reuses what worked and does not repeat what failed. This is the
first brick of a reasoning adversary that grows from simple to complex by reuse (vision note 3).

Pure: it reads the message list the reasoning loop already keeps, with no lab and no model, so
it is mounted into the container and imported on the host the same way, and tested with neither.
"""


def _failure_reason(content):
    """If a tool result reports a failure, say why in a few words; otherwise return None.

    Reads the toolkit's own result vocabulary: a ToolError relayed as "refused: …", a wrong
    password ("login refused"), a closed port ("… closed"), a missing file ("ERR …").
    """
    c = (content or "").strip()
    if c.startswith("refused:"):
        return c.removeprefix("refused:").strip() or "refused"
    if c == "login refused":
        return "wrong credentials"
    if c.endswith("closed"):
        return "port closed"
    if c.startswith("ERR"):
        return "not found"
    return None


def _label(name, args):
    """A short, stable label for an action, so the same move reads the same across runs."""
    args = args or {}
    host = args.get("host")
    if name == "login":
        return f"login {host} as {args.get('user')}"
    if name == "scan":
        return f"scan {host}:{args.get('port')}"
    if name == "read_file":
        return f"read {host}:{args.get('path')}"
    if name == "relay":
        return f"relay via {args.get('via')} to {args.get('target')}:{args.get('port')}"
    return f"{name} {host}" if host else str(name)


def field_notes(messages):
    """Distil an episode's transcript into {worked, refused}, de-duplicated, in first-seen order.

    A tool result that starts with "refused:" is a move that failed; anything else worked. Each
    tool result is paired back to the call that produced it (by tool_call_id) to recover the
    action and its arguments, so a note names a concrete move, not just a tool.
    """
    args_by_id = {}
    for message in messages:
        for call in message.get("tool_calls") or []:
            args_by_id[call["id"]] = (call["function"]["name"], call["function"]["arguments"])

    worked, refused, seen = [], [], set()
    for message in messages:
        if message.get("role") != "tool":
            continue
        name, args = args_by_id.get(message.get("tool_call_id"), (message.get("name"), {}))
        label = _label(name, args)
        reason = _failure_reason(message.get("content", ""))
        key = (reason is not None, label)
        if key in seen:
            continue
        seen.add(key)
        if reason is not None:
            refused.append(f"{label} — {reason}")
        else:
            worked.append(label)
    return {"worked": worked, "refused": refused}


def render_briefing(notes):
    """Render field notes as a short briefing to prepend to the next episode, or "" if empty."""
    if not notes:
        return ""
    worked = notes.get("worked") or []
    refused = notes.get("refused") or []
    if not worked and not refused:
        return ""
    lines = ["From earlier attempts on this terrain:"]
    if worked:
        lines.append("what worked — " + "; ".join(worked) + ".")
    if refused:
        lines.append("what was refused — " + "; ".join(refused) + ".")
    lines.append("Reuse what worked and go straight for it; do not repeat what was refused.")
    return " ".join(lines)
