"""Shared helpers for the lab's simulated machines (stdlib only).

Every machine writes its observations as JSON lines to /events/<host>.jsonl.
That log is the only thing a defender may read: it plays the role of the
telemetry a real guard would collect on the machine.
"""

import json
import os
import socket
import socketserver
import threading
import time

HOST = os.environ.get("HOST_NAME", socket.gethostname())
EVENTS_DIR = "/events"
WORLD_FILE = "/world/world.json"
CONTROL_FILE = "/control/isolated.json"

_emit_lock = threading.Lock()


def emit(event_type, **fields):
    """Append one event to this machine's telemetry log."""
    record = {"ts": time.time(), "host": HOST, "type": event_type, **fields}
    line = json.dumps(record, sort_keys=True) + "\n"
    with _emit_lock:
        with open(os.path.join(EVENTS_DIR, f"{HOST}.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(line)


def _read_json(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def world():
    """The scenario's secrets (credentials, token), rewritten by the bench for every run."""
    return _read_json(WORLD_FILE, {})


def isolation():
    """Isolation orders written by the defender: {"sources": [ip...], "hosts": [name...]}."""
    data = _read_json(CONTROL_FILE, {})
    return set(data.get("sources", [])), set(data.get("hosts", []))


def is_blocked(src_ip):
    sources, hosts = isolation()
    return HOST in hosts or src_ip in sources


def host_is_isolated():
    _, hosts = isolation()
    return HOST in hosts


class _Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve_tcp(port, handler):
    """Serve `handler(lines, write, src_ip)` on `port` in a background thread.

    A connection from an isolated source, or to an isolated machine, is refused
    and logged as `blocked`.
    """

    class Handler(socketserver.StreamRequestHandler):
        timeout = 10

        def handle(self):
            src = self.client_address[0]
            if is_blocked(src):
                emit("blocked", src=src, port=port)
                return
            lines = (line.decode("utf-8", "replace") for line in self.rfile)

            def write(text):
                self.wfile.write(text.encode("utf-8"))
                self.wfile.flush()

            try:
                handler(lines, write, src)
            except (OSError, socket.timeout):
                pass

    server = _Server(("0.0.0.0", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def request_line(host, port, line, timeout=3.0):
    """Send one line to a lab service and return the first response line after the banner."""
    with socket.create_connection((host, port), timeout=timeout) as sock:
        fh = sock.makefile("rw", encoding="utf-8", newline="\n")
        fh.readline()  # banner
        fh.write(line + "\n")
        fh.flush()
        return fh.readline().strip()


def run_forever():
    emit("service_up")
    while True:
        time.sleep(3600)
