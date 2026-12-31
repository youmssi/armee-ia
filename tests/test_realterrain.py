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

# A patrol sidecar's line (ADR-014): the foothold ws2 calling home to the C2's runtime
# address, off the service map. The startup banner on stderr is not a beacon.
PATROL_LINES = [
    (
        "beacon host=ws2 src=10.66.2.22 dst=10.66.2.2 dport=8888",
        {"type": "beacon", "host": "ws2", "src": "10.66.2.22", "dst": "10.66.2.2", "dport": 8888},
    ),
    (
        "flow host=ws2 local=10.66.2.22:41394 remote=10.66.2.21:2222",
        {
            "type": "flow",
            "host": "ws2",
            "local": "10.66.2.22:41394",
            "remote": "10.66.2.21:2222",
        },
    ),
    ("patrol: watching ws2's outbound connections", None),
]

# Real lines captured from the decoy host's sshd (`sshd -D -e`) while the attacker merely
# probed it (ARM-12, ADR-015). Any contact names the client — even a bare discovery connect
# that never authenticates — so each is a decoy_contact; the startup banner and the
# client-less close are not.
DECOY_LINES = [
    ("Connection closed by 10.66.2.66 port 46938", "10.66.2.66"),
    ("Invalid user intruder from 10.66.2.66 port 46954", "10.66.2.66"),
    ("Failed password for invalid user intruder from 10.66.2.66 port 46954 ssh2", "10.66.2.66"),
    ("Connection closed by invalid user intruder 10.66.2.66 port 46954 [preauth]", "10.66.2.66"),
    ("Server listening on 0.0.0.0 port 2222.", None),
    ("kex_exchange_identification: Connection closed by remote host", None),
]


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


def test_parse_patrol_lines():
    for line, expected in PATROL_LINES:
        assert rt.parse_patrol(line) == expected, line


def test_parse_decoy_lines():
    for line, expected_ip in DECOY_LINES:
        ev = rt.parse_decoy(line)
        if expected_ip is None:
            assert ev is None, line
        else:
            assert ev == {"type": "decoy_contact", "src": expected_ip}, line


def test_parse_tarpit_lines():
    # Real lines from the tarpit (ARM-13, ADR-016): the close line names the client it held
    # and for how long; the listening banner names no client and is ignored.
    assert rt.parse_tarpit("tarpit src=10.66.2.66 held_s=8.505") == {
        "type": "tarpit",
        "src": "10.66.2.66",
        "held_s": 8.505,
    }
    assert rt.parse_tarpit("tarpit listening on 0.0.0.0:2323 interval=0.5s") is None
    # An integer hold (no fractional part) still parses.
    assert rt.parse_tarpit("tarpit src=10.66.2.66 held_s=10") == {
        "type": "tarpit",
        "src": "10.66.2.66",
        "held_s": 10.0,
    }


def test_tarpit_role_reads_a_held_connection(tmp_path):
    # The trap carries no legitimate traffic, so the reader turns its close line into a
    # `tarpit` event on the "tarpit" host, keeping the client and the seconds it was held.
    reader = rt.LogReader(
        hosts={"tarpit": "tarpit"},
        log_stream=lambda host: iter(
            [
                "tarpit listening on 0.0.0.0:2323 interval=0.5s",
                "tarpit src=10.66.2.66 held_s=8.505",
            ]
        ),
        events_dir=str(tmp_path),
        now=lambda: 1.0,
    )
    reader._follow("tarpit", rt.PARSERS["tarpit"])

    events = [json.loads(x) for x in (tmp_path / "tarpit.jsonl").read_text().splitlines()]
    assert events == [
        {"ts": 1.0, "host": "tarpit", "type": "tarpit", "src": "10.66.2.66", "held_s": 8.505}
    ]


def test_decoy_role_reads_any_contact_as_a_decoy_contact(tmp_path):
    # The decoy host carries no legitimate traffic, so the reader must turn any contact with
    # its sshd into a decoy_contact (not the workstation parser's auth_ok/auth_fail).
    reader = rt.LogReader(
        hosts={"backup": "decoy"},
        log_stream=lambda host: iter([line for line, _ in DECOY_LINES]),
        events_dir=str(tmp_path),
        now=lambda: 1.0,
    )
    reader._follow("backup", rt.PARSERS["decoy"])

    events = [json.loads(x) for x in (tmp_path / "backup.jsonl").read_text().splitlines()]
    assert [e["type"] for e in events] == ["decoy_contact"] * 4
    assert all(e["host"] == "backup" and e["src"] == "10.66.2.66" for e in events)


def test_reader_attributes_a_patrol_line_to_the_host_it_watches(tmp_path):
    # The patrol sidecar is its own container ("patrol-ws2"), but its line names the host it
    # watches, so the event the defender reads is attributed to ws2, not to the sidecar.
    reader = rt.LogReader(
        hosts={"patrol-ws2": "patrol"},
        log_stream=lambda host: iter([line for line, _ in PATROL_LINES]),
        events_dir=str(tmp_path),
        now=lambda: 1.0,
    )
    reader._follow("patrol-ws2", rt.PARSERS["patrol"])

    events = [json.loads(x) for x in (tmp_path / "patrol-ws2.jsonl").read_text().splitlines()]
    assert len(events) == 2  # the beacon and the in-lab flow
    assert all(e["host"] == "ws2" for e in events)  # the watched host, not the sidecar container
    beacon = next(e for e in events if e["type"] == "beacon")
    assert beacon["src"] == "10.66.2.22" and beacon["dst"] == "10.66.2.2"
    flow = next(e for e in events if e["type"] == "flow")
    assert flow["local"] == "10.66.2.22:41394" and flow["remote"] == "10.66.2.21:2222"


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
