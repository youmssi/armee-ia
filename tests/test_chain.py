"""The adaptive adversary (ARM-50, vision §3): a chain of strategies tried simplest-first,
each falling back to the next on failure. The engine is unit-tested pure; the real scripts
are then run end-to-end against an in-process auth server — real sockets, real code — to prove
the escalation reaches the treasure when guessing fails.
"""

import importlib
import socket
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _attacker(name):
    import sys

    sys.path.insert(0, str(ROOT / "lab" / "attacker"))
    sys.path.insert(0, str(ROOT / "lab" / "shared"))
    try:
        return importlib.import_module(name)
    finally:
        sys.path.pop(0)
        sys.path.pop(0)


# --- the engine, pure ---------------------------------------------------------------


def test_run_chain_stops_at_the_first_success():
    chain = _attacker("chain")
    tried = []

    def make(name, wins):
        def attempt(_ctx):
            tried.append(name)
            return f"{name}-result" if wins else None

        return chain.Strategy(name, "T0000", attempt)

    winner, result, trace = chain.run_chain(
        [make("a", False), make("b", True), make("c", True)], object()
    )
    assert winner == "b"
    assert result == "b-result"
    assert trace == [("a", "failed"), ("b", "success")]
    assert tried == ["a", "b"]  # c is never reached


def test_run_chain_reports_total_failure():
    chain = _attacker("chain")
    strategies = [chain.Strategy(n, "T0000", lambda _c: None) for n in ("a", "b")]
    winner, result, trace = chain.run_chain(strategies, object())
    assert winner is None and result is None
    assert trace == [("a", "failed"), ("b", "failed")]


def test_a_strategy_escalates_on_the_specific_failure_reason():
    # Vision §3: "si telle approche échoue (tel message), on passe à la suivante." A strategy
    # that fails carries a reason; the next strategy's `when` guard decides from it.
    chain = _attacker("chain")

    def fail(reason):
        return lambda _c: chain.Failure(reason)

    tried = []

    def win(name):
        def attempt(_c):
            tried.append(name)
            return f"{name}-ok"

        return attempt

    # "credentials" strategy only applies after a no-password failure, "reach" only after an
    # unreachable one.
    strategies = [
        chain.Strategy("guess", "T0", fail("no_weak_password")),
        chain.Strategy("reach", "T0", win("reach"), when=lambda r: r == "unreachable"),
        chain.Strategy("creds", "T0", win("creds"), when=lambda r: r == "no_weak_password"),
    ]
    winner, result, trace = chain.run_chain(strategies, object())
    assert winner == "creds"
    assert result == "creds-ok"
    assert tried == ["creds"]  # "reach" was skipped: its reason did not match
    assert trace == [("guess", "failed"), ("reach", "skipped"), ("creds", "success")]


def test_the_adversary_presses_the_leaked_account_host():
    # ARM-58: the adaptive adversary presses where it has a lead — the leaked account's host —
    # so guessing is tried there (a strong-only host like ws1), fails, and the leak escalates.
    adaptive = _attacker("adaptive")
    import random

    with_leak = adaptive.Context(random.Random(0), leak=("ws1", "alice", "SECRET"))
    assert with_leak.hosts == ("ws1",)
    # with no lead it falls back to the workstations
    without = adaptive.Context(random.Random(0))
    assert without.hosts == ("ws2", "ws1")


def test_failure_is_falsy_and_carries_its_reason():
    chain = _attacker("chain")
    f = chain.Failure("no_weak_password")
    assert not f
    assert f.reason == "no_weak_password"


def test_the_console_chain_matches_the_real_strategies():
    # The console shows the adaptive chain from a description in console_data; it must not drift
    # from the strategies the attacker actually runs (ARM-52).
    from bench.console_data import _adversary_chain

    adaptive = _attacker("adaptive")
    shown = _adversary_chain()
    assert [c["step"] for c in shown] == [s.name for s in adaptive.STRATEGIES]
    assert [c["technique"] for c in shown] == [s.technique for s in adaptive.STRATEGIES]


def test_the_console_tail_matches_the_pivot_script():
    # The console shows the shared kill-chain tail (loot -> bounce -> objective); it must stay
    # true to the techniques pivot.loot_and_bounce actually records, in order (ARM-54).
    from bench.console_data import _adversary_tail

    pivot = _attacker("pivot")
    tail = _adversary_tail()
    assert [t["technique"] for t in tail] == [pivot.LOOT, pivot.BOUNCE, pivot.COLLECT]


# --- the real scripts, end-to-end over real sockets ---------------------------------


class _AuthServer:
    """A one-host stand-in for a lab workstation: speaks the LOGIN / CAT / RELAY line
    protocol the attack scripts use. Only the leaked credentials are accepted, so the
    wordlist guessing fails and the chain must escalate."""

    VALID = ("admin", "LEAKED-ONLY")  # not in users.txt / passwords.txt

    def __init__(self):
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(8)
        self.port = self.sock.getsockname()[1]
        self.logins = []
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn):
        fh = conn.makefile("rw", encoding="utf-8", newline="\n")
        fh.write("LAB workstation ready\n")
        fh.flush()
        for line in fh:
            parts = line.split()
            if not parts:
                break
            verb = parts[0]
            if verb == "LOGIN":
                ok = (parts[1], parts[2]) == self.VALID
                self.logins.append((parts[1], parts[2], ok))
                fh.write("OK\n" if ok else "NO\n")
            elif verb == "CAT":
                fh.write("contents token:SEKRET\n")
            elif verb == "RELAY":
                fh.write("SECRET flag{reached}\n")
            else:
                fh.write("NO\n")
            fh.flush()
        conn.close()

    def close(self):
        self.sock.close()


@pytest.fixture
def lab_server(monkeypatch, tmp_path):
    kit = _attacker("kit")
    bruteforce = _attacker("bruteforce")
    adaptive = _attacker("adaptive")
    server = _AuthServer()

    # point every target at the in-process server, let it be touched, and record to a temp file
    monkeypatch.setattr(kit, "guard", lambda _host: None)
    monkeypatch.setattr(kit, "GROUNDTRUTH", str(tmp_path / "attacker.jsonl"))
    for host in ("ws1", "ws2"):
        kit.TARGETS[host] = "127.0.0.1"

    class _Session(kit.Session):
        def __init__(self, host, port=server.port, timeout=3.0):
            super().__init__(host, port=port, timeout=timeout)

    monkeypatch.setattr(bruteforce, "Session", _Session)
    monkeypatch.setattr(adaptive, "Session", _Session)
    monkeypatch.setattr("time.sleep", lambda *a, **k: None)  # no jitter waits

    try:
        yield adaptive, server, tmp_path
    finally:
        server.close()


def _ground_truth(path):
    import json

    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_adaptive_falls_back_to_the_leak_and_reaches_the_treasure(lab_server):
    import random

    adaptive, server, tmp_path = lab_server
    leak = ("ws1", "admin", "LEAKED-ONLY")

    reached = adaptive.intrude(random.Random(1), leak=leak)

    assert reached is True, "the chain should reach the treasure via the leaked account"
    # guessing really was tried first (many wordlist logins, all rejected) ...
    assert len(server.logins) > 10
    assert all(not ok for *_, ok in server.logins[:-1])
    assert server.logins[-1] == ("admin", "LEAKED-ONLY", True)  # ... then the leak won
    # the escalation is legible in the ground truth: a failed guess, then a T1078 login,
    # then the objective.
    steps = _ground_truth(tmp_path / "attacker.jsonl")
    techniques = [s["technique"] for s in steps]
    assert "T1110.001" in techniques  # guessing
    assert any(s["technique"] == "T1078" and s["ok"] for s in steps)  # valid-account won
    assert any(s["phase"] == "objective" and s["ok"] for s in steps)  # treasure reached


def test_adaptive_uses_the_guess_when_a_weak_password_works(lab_server):
    import random

    adaptive, server, tmp_path = lab_server
    # make a wordlist pair valid: guessing should win and the leak never be tried.
    server.VALID = ("bob", "123456")
    bruteforce = _attacker("bruteforce")
    monkey_users = ["bob"]
    monkey_pw = ["000000", "123456"]
    original_wordlist = bruteforce.wordlist
    bruteforce.wordlist = lambda name: monkey_users if "user" in name else monkey_pw
    try:
        reached = adaptive.intrude(random.Random(2), leak=("ws1", "admin", "LEAKED-ONLY"))
    finally:
        bruteforce.wordlist = original_wordlist

    assert reached is True
    # the leaked account was never used — guessing already won.
    assert ("admin", "LEAKED-ONLY") not in [(u, p) for u, p, _ in server.logins]
    steps = _ground_truth(tmp_path / "attacker.jsonl")
    assert not any(s["technique"] == "T1078" for s in steps)


def test_adaptive_skips_the_leak_when_the_terrain_is_unreachable(monkeypatch, tmp_path):
    # ARM-53: an unreachable host is not a wrong password. When no host answers, the chain must
    # not waste the leaked account against the dark terrain — the credential escalation is gated
    # on a credential failure, and "unreachable" is a different failure.
    import random

    kit = _attacker("kit")
    bruteforce = _attacker("bruteforce")
    adaptive = _attacker("adaptive")

    # a port with nothing listening: bind to pick a free one, then close it.
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    closed_port = probe.getsockname()[1]
    probe.close()

    monkeypatch.setattr(kit, "guard", lambda _host: None)
    monkeypatch.setattr(kit, "GROUNDTRUTH", str(tmp_path / "attacker.jsonl"))
    for host in ("ws1", "ws2"):
        kit.TARGETS[host] = "127.0.0.1"

    class _Closed(kit.Session):
        def __init__(self, host, port=closed_port, timeout=0.5):
            super().__init__(host, port=port, timeout=timeout)

    monkeypatch.setattr(bruteforce, "Session", _Closed)
    monkeypatch.setattr(adaptive, "Session", _Closed)
    monkeypatch.setattr("time.sleep", lambda *a, **k: None)

    leak = ("ws1", "admin", "LEAKED-ONLY")
    winner, result, trace = adaptive.run_chain(
        adaptive.STRATEGIES, adaptive.Context(random.Random(3), leak=leak)
    )

    assert winner is None and not result
    # guessing failed on an unreachable terrain; valid-account was *skipped*, not tried.
    assert trace == [("guessing", "failed"), ("valid-account", "skipped")]
    # end to end, no breach — the leak was never flung at a host that was not answering.
    assert adaptive.intrude(random.Random(3), leak=leak) is False
    steps = _ground_truth(tmp_path / "attacker.jsonl")
    assert not any(s["technique"] == "T1078" for s in steps)
