"""Turn a real host's logs into the bench's event shape (ARM-8, ADR-009).

The real terrain runs real services — OpenSSH, PostgreSQL, nginx — whose logs are
the signals a production guard reads. This module parses those lines into the same
events the synthetic lab emits (`auth_ok`, `auth_fail`, `db_auth_fail`,
`treasure_access`, `http_request`), plus `db_connection` for the treasure's hunt signal
(ADR-013), so the reference defender, the metrics and the scoreboard need no change.

Two layers:

- **pure parsers** (`parse_sshd`, `parse_postgres`, `parse_nginx`), tested against
  real captured log lines, with no I/O;
- a **follower** (`LogReader`) that tails each service's container logs on the
  bench host and appends the parsed events to `runtime/events/<host>.jsonl`, the
  same file the defender reads.

The patterns match the real output of OpenSSH (`sshd -D -e`), PostgreSQL with
`log_connections=on` and `log_line_prefix='%m [%p] %h '`, and nginx's default
access log. Enforcement of an isolation order on the real terrain is the guard's
reflex (ARM-7); here we read, the defender decides, and the metrics time it.
"""

import json
import os
import re
import subprocess
import threading
import time

# -- pure parsers -------------------------------------------------------------

_IPV4 = r"\d{1,3}(?:\.\d{1,3}){3}"
_SSHD_OK = re.compile(rf"Accepted password for (?P<user>\S+) from (?P<ip>{_IPV4})")
# "Failed password for dave ..." and "Failed password for invalid user ghost ..."
_SSHD_FAIL = re.compile(
    rf"Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>{_IPV4})"
)
# PostgreSQL prefix "%m [%p] %h ": the backend pid sits in "[<pid>]" and the client host
# just after it. A local connection logs "[local]" instead of an address, which has no match.
_PG_PID = re.compile(r"\[(?P<pid>\d+)\]")
_PG_IP = re.compile(rf"\]\s+(?P<ip>{_IPV4})\s")
_NGINX = re.compile(rf'^(?P<ip>{_IPV4}) \S+ \S+ \[[^\]]*\] "(?P<method>\S+) (?P<path>\S+)')


def parse_sshd(line):
    """An OpenSSH auth line -> an event, or None."""
    m = _SSHD_OK.search(line)
    if m:
        return {"type": "auth_ok", "src": m["ip"], "user": m["user"]}
    m = _SSHD_FAIL.search(line)
    if m:
        return {"type": "auth_fail", "src": m["ip"], "user": m["user"]}
    return None


def parse_postgres(line):
    """A PostgreSQL log line -> an event, or None. Only remote clients count: a
    local connection (`[local]`, the health check) carries no address and is
    ignored, so it is never mistaken for an intruder reaching the treasure.

    Each event carries the backend `pid` from the log prefix. It ties a connection to
    its outcome: `db_connection` (received) and then, under the same pid, `treasure_access`
    (authorized) or `db_auth_fail` (rejected). A received whose pid never authenticates is
    an unauthenticated probe — the hunt signal (ADR-013)."""
    m = _PG_IP.search(line)
    if not m:
        return None
    ip = m["ip"]
    pid_m = _PG_PID.search(line)
    pid = pid_m["pid"] if pid_m else None
    if "password authentication failed" in line:
        return {"type": "db_auth_fail", "src": ip, "pid": pid}
    if "connection authorized" in line:
        return {"type": "treasure_access", "src": ip, "pid": pid}
    if "connection received" in line:
        return {"type": "db_connection", "src": ip, "pid": pid}
    return None


def parse_nginx(line):
    """An nginx access line -> an http_request event, or None."""
    m = _NGINX.search(line)
    if m:
        return {"type": "http_request", "src": m["ip"], "path": m["path"]}
    return None


# The parser each role's logs are read with.
PARSERS = {
    "workstation": parse_sshd,
    "decoy": parse_sshd,
    "treasure": parse_postgres,
    "web": parse_nginx,
}


# -- follower -----------------------------------------------------------------


class LogReader:
    """Follow real container logs and write the parsed events the defender reads.

    `log_stream(host)` yields the lines of one service's container (the bench
    supplies it, wrapping `docker|podman compose logs -f`). One reader thread per
    host appends events to `events_dir/<host>.jsonl`, stamped on arrival — the same
    clock as the attacker's ground truth, since both run on this machine.
    """

    def __init__(self, hosts, log_stream, events_dir, now=time.time):
        self.hosts = hosts  # {host_name: role}
        self.log_stream = log_stream
        self.events_dir = events_dir
        self.now = now
        self._threads = []
        self._stop = threading.Event()

    def _write(self, host, event):
        record = {"ts": self.now(), "host": host, **event}
        path = os.path.join(self.events_dir, f"{host}.jsonl")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")

    def _follow(self, host, parser):
        for line in self.log_stream(host):
            if self._stop.is_set():
                return
            event = parser(line)
            if event is not None:
                self._write(host, event)

    def start(self):
        for host, role in self.hosts.items():
            parser = PARSERS.get(role)
            if parser is None:
                continue
            thread = threading.Thread(target=self._follow, args=(host, parser), daemon=True)
            thread.start()
            self._threads.append(thread)
        return self

    def stop(self):
        self._stop.set()


def compose_log_stream(compose_cmd, env=None):
    """A `log_stream(host)` backed by `<engine> compose logs -f <host>`.

    `compose_cmd` is the engine invocation with the file and project already set,
    e.g. ["docker", "compose", "-f", "lab/real/compose.yaml"]. `env` is the process
    environment to run it with; compose interpolates every service in the file (the
    defender's `${LAB_UID:?}` among them), so the caller passes the same environment
    it brings the lab up with.
    """

    def stream(host):
        proc = subprocess.Popen(
            [*compose_cmd, "logs", "--no-log-prefix", "-f", host],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            env=env,
        )
        yield from proc.stdout

    return stream
