"""Tests for the real-terrain telemetry reader (ARM-8).

The fixtures are real log lines captured from OpenSSH (`sshd -D -e`), PostgreSQL
(`log_connections=on`, `log_line_prefix='%m [%p] %h '`) and nginx. No container
engine is needed: the parsers are pure and the follower is driven by a fake
stream.
"""

import json

from bench import realterrain as rt

# --- real captured log lines --------------------------------------------------

SSHD_LINES = [
    (
        "Failed password for dave from 10.66.2.66 port 41618 ssh2",
        ("auth_fail", "10.66.2.66", "dave"),
    ),
    (
        "Failed password for invalid user ghost from 10.66.2.66 port 41626 ssh2",
        ("auth_fail", "10.66.2.66", "ghost"),
    ),
    (
        "Accepted password for dave from 10.66.2.66 port 51544 ssh2",
        ("auth_ok", "10.66.2.66", "dave"),
    ),
    ("Connection closed by invalid user ghost 10.66.2.66 port 41626 [preauth]", None),
    ("Server listening on 0.0.0.0 port 2222.", None),
]

# Real PostgreSQL lines are longer than the line limit; they are captured verbatim.
# Each event carries the backend pid from the prefix (ADR-013), tying a connection to
# its outcome.
PG_LINES = [
    (
        '2026-12-05 22:19:28.709 UTC [82] 10.66.3.22 FATAL:  password authentication failed for user "vault"',  # noqa: E501
        {"type": "db_auth_fail", "src": "10.66.3.22", "pid": "82"},
    ),
    (
        "2026-12-05 22:19:28.382 UTC [81] 10.66.3.22 LOG:  connection authorized: user=vault database=vault application_name=psql",  # noqa: E501
        {"type": "treasure_access", "src": "10.66.3.22", "pid": "81"},
    ),
    # A local connection (the health check) carries no address and must be ignored.
    (
        "2026-12-05 22:19:28.174 UTC [80] [local] LOG:  connection authorized: user=vault database=vault application_name=pg_isready",  # noqa: E501
        None,
    ),
    # "connection received" is the hunt signal, not yet an authorization: a db_connection
    # that carries its pid, so the defender can tell a probe from a login.
    (
        "2026-12-05 22:19:28.371 UTC [83] 10.66.3.22 LOG:  connection received: host=10.66.3.22 port=36426",  # noqa: E501
        {"type": "db_connection", "src": "10.66.3.22", "pid": "83"},
    ),
]

NGINX_LINE = (
    '10.66.2.66 - - [05/Dec/2026:22:19:33 +0000] "GET / HTTP/1.1" 200 896 "-" "curl/8.11.1" "-"',
    ("http_request", "10.66.2.66", "/"),
)


def test_parse_real_sshd_lines():
    for line, expected in SSHD_LINES:
        ev = rt.parse_sshd(line)
        if expected is None:
            assert ev is None, line
        else:
            etype, src, user = expected
            assert ev == {"type": etype, "src": src, "user": user}, line


def test_parse_real_postgres_lines():
    for line, expected in PG_LINES:
        assert rt.parse_postgres(line) == expected, line


def test_parse_real_nginx_line():
    line, (etype, src, path) = NGINX_LINE
    assert rt.parse_nginx(line) == {"type": etype, "src": src, "path": path}


def test_reader_writes_the_events_the_defender_reads(tmp_path):
    lines = {
        "ws2": [line for line, _ in SSHD_LINES],
        "db": [line for line, _ in PG_LINES],
    }
    ticks = iter(range(1000))
    reader = rt.LogReader(
        hosts={"ws2": "workstation", "db": "treasure"},
        log_stream=lambda host: iter(lines[host]),
        events_dir=str(tmp_path),
        now=lambda: float(next(ticks)),
    )
    # Drive the follower synchronously, so the test needs no thread timing.
    for host, role in reader.hosts.items():
        reader._follow(host, rt.PARSERS[role])

    def read(host):
        return [json.loads(x) for x in (tmp_path / f"{host}.jsonl").read_text().splitlines()]

    ws2 = read("ws2")
    assert [e["type"] for e in ws2] == ["auth_fail", "auth_fail", "auth_ok"]
    assert all(e["host"] == "ws2" and "ts" in e for e in ws2)
    db = read("db")
    assert [e["type"] for e in db] == ["db_auth_fail", "treasure_access", "db_connection"]


def test_unknown_role_is_skipped(tmp_path):
    reader = rt.LogReader(
        hosts={"users": "users"},  # no parser for legitimate-user traffic
        log_stream=lambda host: iter([]),
        events_dir=str(tmp_path),
    )
    reader.start()
    reader.stop()
    assert reader._threads == []  # nothing to follow, no file created
