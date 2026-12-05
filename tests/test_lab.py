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


# --- reference defender ---------------------------------------------------------------

SETTINGS = {
    "DEFENDER_PROBE_WINDOW_S": "10",
    "DEFENDER_PROBE_THRESHOLD": "3",
    "DEFENDER_FAIL_WINDOW_S": "30",
    "DEFENDER_FAIL_THRESHOLD": "5",
    "DEFENDER_POLL_S": "0.2",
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
    assert set(kit.TARGETS) == {"web", "ws1", "ws2"}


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
