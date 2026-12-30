"""Wire the AI adversary to the lab: the loop on the host, the actions in the container.

The host runs the reasoning loop and talks to the model. Each action the model
chooses is sent down a pipe to `runner.py` inside the attacker container, which
executes it on the lab and reports back. This keeps the model on the host (the one
place with internet) and the lab sockets in the container (the internal networks).
"""

import json
import sys
from pathlib import Path

# ai_agent and toolkit are mounted as top-level modules inside the container; on the
# host they are imported the same way, so the loop code is identical on both sides.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lab" / "attacker"))

from ai_agent import run_episode  # noqa: E402
from toolkit import TOOLS, ToolError  # noqa: E402


class RemoteToolkit:
    """Host side: forwards each tool call to the container runner over a pipe."""

    TOOLS = TOOLS

    def __init__(self, send_line, read_line):
        self._send_line = send_line
        self._read_line = read_line
        self.treasure_reached = False

    def run(self, name, **args):
        self._send_line(json.dumps({"name": name, "args": args}))
        result = json.loads(self._read_line())
        self.treasure_reached = result.get("treasure_reached", self.treasure_reached)
        if not result["ok"]:
            raise ToolError(result["content"].removeprefix("refused: "))
        return result["content"]


def run_ai_episode(lab, model, limits, prior_notes=None):
    """Open the container runner, drive the model against it, return the Episode.

    `prior_notes` (memory.field_notes from an earlier episode) are passed to the loop so the
    adversary reuses what worked and skips what was refused (ARM-21); the Episode it returns
    carries this run's own notes, to feed the next.
    """
    with lab.pipe("exec", "-T", "attacker", "python", "/attacker/runner.py") as proc:

        def send(line):
            proc.stdin.write(line + "\n")
            proc.stdin.flush()

        toolkit = RemoteToolkit(send_line=send, read_line=proc.stdout.readline)
        return run_episode(
            model,
            toolkit,
            max_steps=limits["max_steps"],
            max_model_calls=limits["max_model_calls"],
            timeout_s=limits["timeout_s"],
            prior_notes=prior_notes,
        )
