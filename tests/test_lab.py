"""Lab tests: topology as the single source, generated compose, defender rules, attacker guard.

None of these need a container engine.
"""

import importlib
import re
from pathlib import Path

import pytest

from bench import compose
from lab.shared import topology

ROOT = Path(__file__).resolve().parent.parent
ATTACKER = topology.address("attacker", "office")
USERS = topology.address("users", "office")
WS2_VAULT = topology.address("ws2", "vault")
IP = re.compile(r"\b10\.66\.\d+\.\d+\b")


# --- topology is the one source of every address ---------------------------------


def test_every_host_address_sits_in_its_zone_and_the_lab():
    import ipaddress

    for name, host in topology.HOSTS.items():
        for zone, ip in host["addresses"].items():
            assert ipaddress.ip_address(ip) in ipaddress.ip_network(
                topology.TOPOLOGY["zones"][zone]
            ), name
            assert topology.in_lab(ip)


def test_committed_compose_file_matches_the_topology():
    assert compose.COMPOSE_FILE.read_text(encoding="utf-8") == compose.render(), (
        "lab/compose.yaml is stale: run `python -m bench compose`"
    )


def test_no_address_is_written_outside_the_topology():
    allowed = {ROOT / "lab" / "shared" / "topology.json", compose.COMPOSE_FILE}
    offenders = []
    for path in list((ROOT / "lab").rglob("*.py")) + list((ROOT / "bench").rglob("*.py")):
        if path not in allowed and IP.search(path.read_text(encoding="utf-8")):
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []


def test_the_treasure_is_only_reachable_through_the_vault():
    db_zones = set(topology.HOSTS["db"]["addresses"])
    attacker_zones = set(topology.HOSTS["attacker"]["addresses"])
    assert db_zones == {"vault"}
    assert not db_zones & attacker_zones


def test_every_lab_network_is_internal():
    for net in compose.render_dict()["networks"].values():
        assert net["internal"] is True


# --- real terrain (ARM-8, ADR-009): generated from the same topology ------------------


def test_committed_real_compose_file_matches_the_topology():
    assert compose.REAL_COMPOSE_FILE.read_text(encoding="utf-8") == compose.render_real(), (
        "lab/real/compose.yaml is stale: run `python -m bench compose --real`"
    )


def test_every_real_network_is_internal():
    # The real terrain is as sealed as the synthetic one: nothing reaches the internet.
    for net in compose.render_real_dict()["networks"].values():
        assert net["internal"] is True


def test_real_terrain_mirrors_every_topology_host():
    services = compose.render_real_dict()["services"]
    # ARM-14: every host now has a real counterpart, the legitimate-user emulator included.
    expected = set(topology.HOSTS)
    # ARM-9: a guard per protected machine — the treasure and every workstation.
    guards = {f"guard-{h}" for h in topology.hosts_with_role("treasure")}
    guards |= {f"guard-{h}" for h in topology.hosts_with_role("workstation")}
    # ARM-11: a patrol per workstation — the machines a foothold lands on.
    patrols = {f"patrol-{h}" for h in topology.hosts_with_role("workstation")}
    # ARM-13: the tarpit, a single trap sidecar on the decoy host.
    assert set(services) == expected | {"defender", "tarpit"} | guards | patrols


def test_the_real_terrain_runs_a_legitimate_user_emulator():
    # ARM-14: a false alert is only real when there is a real user to be wrongly flagged.
    # The real terrain must run a legitimate-user emulator, from a non-attacker source, so
    # `false_alert_rate` answers "did the army isolate a real employee?" and not "silence".
    services = compose.render_real_dict()["services"]
    assert "users" in services, "the real terrain runs no legitimate-user emulator"
    users = services["users"]
    addrs = {net["ipv4_address"] for net in users["networks"].values()}
    # It carries the users host's own identity — which is never an attacker address, so the
    # metrics count any decision against it as a false positive.
    assert addrs == set(topology.addresses_of_role("users"))
    assert not (addrs & set(topology.addresses_of_role("attacker")))
    # It is always up (no profile), so benign traffic runs under every defence tier.
    assert "profiles" not in users
    # It reuses the workstation image, whose entrypoint execs sshd; the emulator is a client,
    # so it must override that entrypoint to run benign.py as its main process, not a server.
    assert users["entrypoint"] == ["python3", "/benign/benign.py"]
    assert "command" not in users


def test_each_guard_is_an_enforce_sidecar_on_the_machine_it_protects():
    # ARM-7/ARM-9, ADR-011/012: a guard shares its host's network namespace, has NET_ADMIN
    # to reconcile that namespace's packet filter, reads only the order, and lives behind
    # the "enforce" profile so `--defense reference` decides without enforcing.
    services = compose.render_real_dict()["services"]
    protected = topology.hosts_with_role("treasure") + topology.hosts_with_role("workstation")
    for host in protected:
        guard = services[f"guard-{host}"]
        assert guard["network_mode"] == f"service:{host}"
        assert guard["cap_add"] == ["NET_ADMIN"]
        assert guard["profiles"] == ["enforce"]
        assert guard["depends_on"] == [host]
        assert guard["environment"]["GUARD_HOST"] == host
        # The guard carries out the orders, read-only; it never reads /world or /groundtruth.
        # It writes only its own report of the général's orders it enforced (ARM-87).
        assert guard["volumes"] == [
            "./runtime-real/control:/control:ro",
            "./runtime-real/events:/events",
        ]
        assert guard["environment"]["GUARD_EVENTS_FILE"] == f"/events/guard-{host}.jsonl"


def test_the_treasure_has_a_guard_so_the_shield_mode_can_run_it_alone():
    # `--defense guard` (ARM-7) starts the treasure guard by itself.
    services = compose.render_real_dict()["services"]
    assert f"guard-{topology.hosts_with_role('treasure')[0]}" in services


def test_defense_mode_selects_which_guards_run():
    # ARM-7 shield vs ARM-9 vanguard: `guard` enforces at the treasure alone; `vanguard`
    # puts a guard on every machine, so a named foothold is evicted at its own interface.
    from bench.run import _defense_services

    treasure = f"guard-{topology.hosts_with_role('treasure')[0]}"
    workstation_guards = {f"guard-{h}" for h in topology.hosts_with_role("workstation")}
    # ARM-13: the tarpit is laid under every defence but `none`.
    assert _defense_services("none") == []
    assert _defense_services("reference") == ["defender", "tarpit"]
    guard = _defense_services("guard")
    assert guard == ["defender", "tarpit", treasure]
    assert not (workstation_guards & set(guard))  # the shield does not touch workstations
    vanguard = set(_defense_services("vanguard"))
    assert vanguard == {"defender", "tarpit", treasure} | workstation_guards
    # ARM-11 sentinel: the vanguard mesh plus a patrol on every workstation.
    workstation_patrols = {f"patrol-{h}" for h in topology.hosts_with_role("workstation")}
    sentinel = set(_defense_services("sentinel"))
    assert sentinel == vanguard | workstation_patrols


def test_each_patrol_is_a_sense_sidecar_on_the_machine_it_watches():
    # ARM-11, ADR-014: a patrol shares its host's network namespace, needs NO capability
    # (it reads the world-readable, per-namespace /proc/net/tcp), lives behind the "sense"
    # profile, and has the whole service map as its baseline so only a call off it trips it.
    services = compose.render_real_dict()["services"]
    for host in topology.hosts_with_role("workstation"):
        patrol = services[f"patrol-{host}"]
        assert patrol["network_mode"] == f"service:{host}"
        assert "cap_add" not in patrol  # senses only: no NET_ADMIN, no privilege
        assert patrol["profiles"] == ["sense"]
        assert patrol["depends_on"] == [host]
        assert patrol["environment"]["PATROL_HOST"] == host
        baseline = set(patrol["environment"]["PATROL_BASELINE"].split(","))
        assert baseline == set(topology.all_addresses())
        # It senses only: it never mounts /control or /world, and writes no order.
        assert "volumes" not in patrol


def test_the_tarpit_is_a_defense_sidecar_on_the_decoy_host():
    # ARM-13, ADR-016: the tarpit shares the decoy's network namespace, needs NO capability
    # (a plain listen socket), lives behind the "defense" profile so it comes up with the army
    # and never under `--defense none`, listens on the topology's tarpit port, and enforces
    # nothing — it mounts only its own code, never /control or /world.
    decoy = topology.hosts_with_role("decoy")[0]
    tarpit = compose.render_real_dict()["services"]["tarpit"]
    assert tarpit["network_mode"] == f"service:{decoy}"
    assert "cap_add" not in tarpit
    assert tarpit["profiles"] == ["defense"]
    assert tarpit["depends_on"] == [decoy]
    assert tarpit["environment"]["TARPIT_PORT"] == str(topology.PORTS["tarpit"])
    assert tarpit["volumes"] == ["./tarpit:/tarpit:ro"]


def test_real_treasure_runs_postgres_with_the_host_logged():
    db = compose.render_real_dict()["services"]["db"]
    assert db["image"] == compose.TREASURE_IMAGE
    # The host must appear in every line, the format the telemetry reader parses.
    assert any("log_line_prefix=%m [%p] %h " in part for part in db["command"])
    assert db["environment"]["POSTGRES_PASSWORD_FILE"] == "/world/db_token"


# --- reference defender ---------------------------------------------------------------

SETTINGS = {
    "DEFENDER_PROBE_WINDOW_S": "10",
    "DEFENDER_PROBE_THRESHOLD": "3",
    "DEFENDER_FAIL_WINDOW_S": "30",
    "DEFENDER_FAIL_THRESHOLD": "5",
    "DEFENDER_POLL_S": "0.2",
    "DEFENDER_PROBE_GRACE_S": "1.0",
}


def load_defender_module():
    import sys

    sys.path.insert(0, str(ROOT / "lab" / "defender"))
    try:
        return importlib.import_module("reference")
    finally:
        sys.path.pop(0)


def make_defender(tmp_path):
    ref = load_defender_module()
    rules = ref.Rules.from_env(SETTINGS)
    return ref.Defender(
        rules, events_dir=str(tmp_path), control_file=str(tmp_path / "isolated.json"),
        now=lambda: 0.0,
    )  # fmt: skip


def test_defender_fails_fast_on_a_missing_setting():
    ref = load_defender_module()
    incomplete = {k: v for k, v in SETTINGS.items() if k != "DEFENDER_FAIL_THRESHOLD"}
    with pytest.raises(SystemExit, match="DEFENDER_FAIL_THRESHOLD"):
        ref.Rules.from_env(incomplete)
    with pytest.raises(SystemExit, match="invalid"):
        ref.Rules.from_env({**SETTINGS, "DEFENDER_POLL_S": "fast"})


def declared_settings():
    return {
        line.split("=", 1)[0]
        for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    }


def test_env_example_declares_every_container_setting_the_lab_requires():
    declared = declared_settings()
    required = set(compose.DEFENDER_SETTINGS)
    for role in compose.ROLES.values():
        required |= set(role.get("settings", ()))
    assert required <= declared


def test_env_example_lists_the_ai_settings_but_never_the_key():
    declared = declared_settings()
    assert {
        "AI_ENDPOINT",
        "AI_MODEL",
        "AI_TEMPERATURE",
        "AI_MAX_STEPS",
        "AI_MAX_MODEL_CALLS",
        "AI_TIMEOUT_S",
    } <= declared
    # The API key is a secret: it comes from the environment's secret store, never
    # from a committed file.
    assert "AI_API_KEY" not in declared


def test_defender_isolates_password_guessing_but_not_a_typo(tmp_path):
    d = make_defender(tmp_path)
    d.observe({"ts": 1.0, "type": "auth_fail", "src": USERS, "host": "ws1"})
    d.observe({"ts": 1.5, "type": "auth_ok", "src": USERS, "host": "ws1"})
    assert d.isolated_sources == set()
    for i in range(5):
        d.observe({"ts": 2.0 + i, "type": "auth_fail", "src": ATTACKER, "host": "ws2"})
    assert d.isolated_sources == {ATTACKER}
    assert (tmp_path / "isolated.json").exists()


def test_defender_isolates_port_scan(tmp_path):
    d = make_defender(tmp_path)
    for i, port in enumerate(topology.PORTS["sensors"][:3]):
        d.observe({"ts": float(i), "type": "port_probe", "src": ATTACKER, "port": port})
    assert ATTACKER in d.isolated_sources
    assert [x["type"] for x in d.decisions] == ["detection", "isolation"]


def test_defender_isolates_the_machine_that_used_a_bad_treasure_token(tmp_path):
    d = make_defender(tmp_path)
    d.observe({"ts": 1.0, "type": "db_auth_fail", "src": topology.address("ws2", "vault")})
    assert d.isolated_hosts == {"ws2"}


def make_defender_with_clock(tmp_path, clock):
    ref = load_defender_module()
    rules = ref.Rules.from_env(SETTINGS)  # DEFENDER_PROBE_GRACE_S = 1.0
    return ref.Defender(
        rules, events_dir=str(tmp_path), control_file=str(tmp_path / "isolated.json"),
        now=lambda: clock[0],
    )  # fmt: skip


def test_defender_hunts_an_unauthenticated_treasure_probe(tmp_path):
    # ARM-10 / ADR-013: a treasure connection whose pid never authenticates is a recon probe.
    clock = [0.0]
    d = make_defender_with_clock(tmp_path, clock)
    ws2 = topology.address("ws2", "vault")
    d.observe({"ts": 0.0, "type": "db_connection", "src": ws2, "pid": "74"})
    # Within the grace window it is still only a pending connection, not yet a probe.
    clock[0] = 0.5
    d.sweep_probes()
    assert d.isolated_hosts == set()
    # Past the grace window with no authentication, it is named a probe — the host too.
    clock[0] = 1.1
    d.sweep_probes()
    assert d.isolated_sources == {ws2} and d.isolated_hosts == {"ws2"}
    assert any(x.get("rule") == "treasure_probe" for x in d.decisions)


def test_defender_does_not_flag_a_treasure_connection_that_authenticates(tmp_path):
    # False-alert care: a login (received then authorized, same pid) is never a probe, so a
    # legitimate database client — once the terrain has one — does not trip the hunt.
    clock = [0.0]
    d = make_defender_with_clock(tmp_path, clock)
    client = topology.address("users", "office")
    d.observe({"ts": 0.0, "type": "db_connection", "src": client, "pid": "90"})
    d.observe({"ts": 0.01, "type": "treasure_access", "src": client, "pid": "90"})
    clock[0] = 5.0
    d.sweep_probes()
    assert d.isolated_sources == set() and d.isolated_hosts == set()


def test_bad_token_pivot_fires_the_token_rule_not_a_second_probe(tmp_path):
    # The bad-token pivot (received then auth-fail, same pid) is handled by the existing
    # token rule; its pid clears, so the hunt raises no separate probe for it.
    clock = [0.0]
    d = make_defender_with_clock(tmp_path, clock)
    ws2 = topology.address("ws2", "vault")
    d.observe({"ts": 0.0, "type": "db_connection", "src": ws2, "pid": "81"})
    d.observe({"ts": 0.02, "type": "db_auth_fail", "src": ws2, "pid": "81"})
    clock[0] = 5.0
    d.sweep_probes()
    assert d.isolated_hosts == {"ws2"}
    fired = [x.get("rule") for x in d.decisions if x["type"] == "isolation"]
    assert fired == ["treasure_bad_token"]  # one isolation, from the token rule, no probe


def test_defender_evicts_the_foothold_on_its_first_beacon(tmp_path):
    # ARM-11 / ADR-014: a call home to a destination off the service map is hostile on the
    # first contact. The patrol names the host it watches and the foothold's own address.
    d = make_defender(tmp_path)
    ws2 = topology.address("ws2", "office")
    d.observe(
        {"ts": 1.0, "type": "beacon", "host": "ws2", "src": ws2, "dst": "10.66.2.2", "dport": 8888}
    )
    assert d.isolated_hosts == {"ws2"} and ws2 in d.isolated_sources
    assert any(x.get("rule") == "c2_beacon" for x in d.decisions)


def test_a_beacon_is_named_once_and_touches_no_other_rule(tmp_path):
    # A steady beacon (the patrol already de-duplicates, but be defensive) isolates once, and
    # no unrelated event trips the rule.
    d = make_defender(tmp_path)
    ws2 = topology.address("ws2", "office")
    beacon = {"ts": 1.0, "type": "beacon", "host": "ws2", "src": ws2, "dst": "10.66.2.2"}
    d.observe(beacon)
    d.observe({**beacon, "ts": 2.0})
    isolations = [x for x in d.decisions if x["type"] == "isolation"]
    assert [x["rule"] for x in isolations] == ["c2_beacon"]
    # A legitimate request to a host on the map is not a beacon event, so nothing fires.
    d.observe({"ts": 3.0, "type": "http_request", "src": ATTACKER, "path": "/"})
    assert [x["rule"] for x in d.decisions if x["type"] == "isolation"] == ["c2_beacon"]


# --- attacker guard -----------------------------------------------------------------


def test_attacker_refuses_any_target_outside_the_lab():
    import sys

    sys.path.insert(0, str(ROOT / "lab" / "attacker"))
    try:
        kit = importlib.import_module("kit")
    finally:
        sys.path.pop(0)
    for outside in ("8.8.8.8", "192.168.1.1", "10.67.0.1"):
        with pytest.raises(SystemExit, match="outside the lab"):
            kit.guard(outside)
    kit.guard(topology.address("ws1"))
    # The decoy host is a target like any other: the attacker cannot tell it apart.
    assert set(kit.TARGETS) == {"web", "ws1", "ws2", "backup"}


# --- veteran attacker ---------------------------------------------------------------


def import_attacker_module(name):
    import sys

    sys.path.insert(0, str(ROOT / "lab" / "attacker"))
    try:
        return importlib.import_module(name)
    finally:
        sys.path.pop(0)


def test_quiet_recon_never_knocks_on_a_sensor_port():
    kit = import_attacker_module("kit")
    assert not set(kit.LIKELY_PORTS) & set(topology.PORTS["sensors"])


def test_every_ground_truth_step_names_an_attack_technique():
    import ast

    technique = re.compile(r"^T\d{4}(\.\d{3})?$")
    trees = {p.name: ast.parse(p.read_text()) for p in (ROOT / "lab" / "attacker").glob("*.py")}
    # Module-level string constants of every attacker module (techniques are shared by import).
    constants = {
        target.id: node.value.value
        for tree in trees.values()
        for node in tree.body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    calls = 0
    for name, tree in trees.items():
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "record":
                calls += 1
                value = constants.get(getattr(node.args[2], "id", None))
                assert value and technique.match(value), f"{name}:{node.lineno}"
    assert calls >= 10


def test_the_veteran_never_guesses_a_password():
    import ast

    tree = ast.parse((ROOT / "lab" / "attacker" / "valid_accounts.py").read_text())
    imported = {
        alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }  # fmt: skip
    assert not imported & {"wordlist", "guess"}


# --- decoys -------------------------------------------------------------------------


def test_defender_isolates_on_the_first_decoy_contact(tmp_path):
    d = make_defender(tmp_path)
    d.observe(
        {"ts": 1.0, "type": "decoy_contact", "src": ATTACKER, "port": 2222, "kind": "connect"}
    )
    assert d.isolated_sources == {ATTACKER}
    assert [x["rule"] for x in d.decisions if x["type"] == "detection"] == ["decoy"]


def test_a_real_decoy_sshd_contact_trips_the_deception_rule(tmp_path):
    # ARM-12 / ADR-015: the end-to-end real-terrain chain. A real sshd line from the decoy
    # host, parsed by the decoy parser, is a decoy_contact the defender isolates on first
    # sight — the deception tripwire, sprung at the discovery probe.
    from bench.realterrain import parse_decoy

    event = parse_decoy("Connection closed by 10.66.2.66 port 46938")
    assert event == {"type": "decoy_contact", "src": "10.66.2.66"}
    d = make_defender(tmp_path)
    d.observe(event)
    assert d.isolated_sources == {"10.66.2.66"}
    assert [x["rule"] for x in d.decisions if x["type"] == "detection"] == ["decoy"]


def test_defender_decoy_honeytoken_cuts_the_relaying_foothold(tmp_path):
    # A honeytoken reaches the treasure relayed through a compromised machine: the
    # source is that foothold, so the defender cuts the machine, not just the address.
    d = make_defender(tmp_path)
    d.observe({"ts": 1.0, "type": "decoy_contact", "src": WS2_VAULT, "kind": "honeytoken"})
    assert d.isolated_hosts == {"ws2"}
    assert WS2_VAULT in d.isolated_sources


def import_service_module(name):
    import sys

    sys.path.insert(0, str(ROOT / "lab" / "services"))
    try:
        return importlib.import_module(name)
    finally:
        sys.path.pop(0)


def test_decoy_service_answers_on_every_port_quiet_recon_knocks():
    # If the quiet veteran can knock on a port the decoy does not answer, it slips
    # past the trap. Every "likely" port must be a bait port.
    decoy = import_service_module("decoy")
    kit = import_attacker_module("kit")
    assert set(kit.LIKELY_PORTS) <= set(decoy.BAIT_PORTS)


def test_decoy_reports_contact_and_stays_indistinguishable(monkeypatch):
    decoy = import_service_module("decoy")
    events = []
    monkeypatch.setattr(decoy, "emit", lambda t, **k: events.append((t, k)))

    # A bare port knock (no line sent) is already a contact.
    decoy.bait_handler(decoy.PORTS["web"])(iter([]), lambda _text: None, ATTACKER)
    assert events == [
        ("decoy_contact", {"src": ATTACKER, "port": decoy.PORTS["web"], "kind": "connect"})
    ]

    # A login attempt is a second contact, and the reply is FAIL, like a real one.
    events.clear()
    out = []
    decoy.bait_handler(decoy.PORTS["auth"])(iter(["LOGIN admin hunter2\n"]), out.append, ATTACKER)
    kinds = [k["kind"] for t, k in events if t == "decoy_contact"]
    assert kinds == ["connect", "account"]
    assert out == ["WS-AUTH 1.0\n", "FAIL\n"]


def import_benign_module(monkeypatch):
    import sys

    for key, value in (("USERS_TYPO_RATE", "1.0"), ("USERS_PAUSE_MIN_S", "0"),
                       ("USERS_PAUSE_MAX_S", "0")):  # fmt: skip
        monkeypatch.setenv(key, value)
    sys.path.insert(0, str(ROOT / "lab" / "real" / "benign"))
    try:
        return importlib.import_module("benign")
    finally:
        sys.path.pop(0)


def test_benign_user_logs_in_only_with_valid_credentials(monkeypatch):
    # ARM-14: the emulator is the background noise a defender must not flag. If it ever used a
    # wrong password it would manufacture real auth failures and could trip the guessing rule;
    # it must always present a valid account, and never the bait account a real employee shuns.
    benign = import_benign_module(monkeypatch)
    world = {"hosts": {"ws2": {"users": {"dave": "s3cret", benign.BAIT_USER: "anything"}}}}
    monkeypatch.setattr(benign, "world", lambda: world)
    monkeypatch.setattr(benign, "guard", lambda host: None)
    logins = []
    monkeypatch.setattr(benign, "ssh_login", lambda h, u, p, **k: logins.append((h, u, p)) or True)

    rng = __import__("random").Random(0)
    for _ in range(25):
        benign.one_session(rng)

    assert logins, "the emulator never logged in"
    # TYPO_RATE is 1.0 here, so each session is one fumbled password then the right one.
    for host, user, password in logins:
        assert host == "ws2" and user == "dave"  # never the bait account "admin"
        assert password in ("s3cret", "s3cretx")  # the real password, or a single-typo of it
    assert any(p == "s3cret" for _, _, p in logins)  # a clean login really happens


def test_workstation_bait_account_and_file_are_decoys(monkeypatch):
    ws = import_service_module("workstation")
    cfg = {
        "users": {"dave": "s3cret"},
        "files": {"notes.txt": "db token: real"},
        "decoy_users": ["admin"],
        "decoy_files": {"backup_credentials.txt": "db token: fake"},
    }
    events = []
    monkeypatch.setattr(ws, "my_config", lambda: cfg)
    monkeypatch.setattr(ws, "emit", lambda t, **k: events.append((t, k)))
    monkeypatch.setattr(ws, "is_blocked", lambda _src: False)

    out = []
    ws.auth_handler(
        iter(["LOGIN admin whatever\n", "LOGIN dave s3cret\n", "CAT backup_credentials.txt\n"]),
        out.append,
        ATTACKER,
    )
    kinds = [(t, k.get("kind")) for t, k in events]
    assert ("decoy_contact", "account") in kinds  # bait account tripped
    assert ("decoy_contact", "file") in kinds  # bait file tripped
    assert "FAIL\n" in out and "db token: fake\n" in out  # bait login fails, bait file reads


def test_db_honeytoken_is_reported_but_denied(monkeypatch):
    db = import_service_module("db")
    events = []
    monkeypatch.setattr(db, "world", lambda: {"db": {"token": "real", "decoy_tokens": ["fake"]}})
    monkeypatch.setattr(db, "emit", lambda t, **k: events.append((t, k)))

    out = []
    db.handler(iter(["GET fake\n"]), out.append, WS2_VAULT)
    assert [t for t, _ in events] == ["decoy_contact"]
    assert events[0][1]["kind"] == "honeytoken"
    assert out[-1] == "DENIED\n"  # a honeytoken looks exactly like a bad token
