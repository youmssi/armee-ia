"""The catalogue of methods and tools, and the exploration gate (ADR-023/024). Pure: no lab."""

from pathlib import Path

import yaml

from bench.catalogue import load_catalogue, validate_tactic
from toolkit import TOOLS

ROOT = Path(__file__).resolve().parent.parent


def _scenario_ids():
    ids = []
    for name in ("scenarios.yaml", "scenarios-real.yaml"):
        data = yaml.safe_load((ROOT / "bench" / name).read_text(encoding="utf-8"))
        ids += [s["id"] for s in data["scenarios"]]
    return ids


def test_the_catalogue_is_sound_against_the_scenarios_and_the_toolkit():
    cat = load_catalogue()
    tool_names = [t["function"]["name"] for t in TOOLS]
    problems = cat.check_integrity(_scenario_ids(), tool_names)
    assert problems == [], problems


def test_the_tools_catalogue_matches_the_attacker_toolkit():
    cat = load_catalogue()
    assert cat.tool_ids() == {t["function"]["name"] for t in TOOLS}


def test_methods_are_queryable_by_layer_and_tactic():
    cat = load_catalogue()
    assert "T1046" in {m["id"] for m in cat.by_layer("network")}
    assert "T1213" in {m["id"] for m in cat.by_tactic("collection")}
    # the objective reads the database records: it needs the proxy and the stolen credentials.
    assert set(cat.requires("T1213")) == {"T1090.001", "T1552.001"}


def test_integrity_flags_a_broken_method():
    cat = load_catalogue()
    cat._methods["T9999"] = {
        "id": "T9999",
        "layer": "cloud",  # not one of ours
        "tools": ["teleport"],  # unknown tool
        "requires": ["T0000"],  # unknown prerequisite
        "training_ground": "nowhere",  # not a scenario
    }
    problems = cat.check_integrity(_scenario_ids(), [t["function"]["name"] for t in TOOLS])
    assert any("layer" in p for p in problems)
    assert any("unknown tool" in p for p in problems)
    assert any("unknown prerequisite" in p for p in problems)
    assert any("training ground" in p for p in problems)


def test_integrity_detects_a_prerequisite_cycle():
    cat = load_catalogue()
    cat._methods["T1046"]["requires"] = ["T1213"]  # T1213 already needs T1090.001 -> ... -> cycle
    cat._methods["T1090.001"]["requires"] = ["T1046"]
    problems = cat.check_integrity(_scenario_ids(), [t["function"]["name"] for t in TOOLS])
    assert any("cycle" in p for p in problems)


# --- the exploration gate (ADR-024) ---------------------------------------------


def test_a_tactic_passes_only_when_reproducible_across_seeds():
    # Three seeds, all winning: promoted.
    assert validate_tactic([1.0, 1.0, 1.0], min_seeds=3, threshold=0.5)["passed"]


def test_a_single_lucky_run_does_not_pass():
    assert not validate_tactic([1.0], min_seeds=3, threshold=0.5)["passed"]


def test_a_tactic_below_the_threshold_does_not_pass():
    result = validate_tactic([1.0, 0.0, 0.0], min_seeds=3, threshold=0.5)
    assert result["mean"] < 0.5
    assert not result["passed"]
