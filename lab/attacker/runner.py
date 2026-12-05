"""Runs inside the attacker container: executes one episode's actions on the lab.

The reasoning loop lives on the bench host (it needs the model, hence the
internet). This process holds the lab-facing side: the open sessions and the
sockets to the lab machines, which only a container on the internal networks can
reach. It reads one JSON action request per line on stdin and writes one JSON
result per line on stdout, so the host drives it over a pipe.
"""

import json
import sys

from toolkit import ToolError, Toolkit

from kit import TARGETS, Session, record, tcp_open


def open_session(host):
    return Session(TARGETS[host])


def scan_port(host, port):
    return tcp_open(TARGETS[host], port)


def main(stdin=sys.stdin, stdout=sys.stdout):
    toolkit = Toolkit(record, open_session, scan_port)
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        request = json.loads(line)
        try:
            content = toolkit.run(request["name"], **request.get("args", {}))
            result = {"ok": True, "content": content}
        except ToolError as exc:
            result = {"ok": False, "content": f"refused: {exc}"}
        except (OSError, ConnectionError) as exc:
            result = {"ok": False, "content": f"action failed: {exc}"}
        result["treasure_reached"] = toolkit.treasure_reached
        stdout.write(json.dumps(result) + "\n")
        stdout.flush()


if __name__ == "__main__":
    main()
