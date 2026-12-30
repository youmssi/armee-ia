"""Promotion to the playbook (ADR-024): graduate a tactic validated on the real terrain. Pure."""

from bench.catalogue import load_catalogue
from bench.promote import playbook_entry, write_playbook


def test_a_tactic_reproducible_on_the_real_terrain_is_promoted():
    cat = load_catalogue()
    entry = playbook_entry("T1110", cat, terrain="real", scores=[1.0, 1.0, 1.0])
    assert entry["promoted"]
    assert entry["method"] == "T1110"
    assert entry["name"] == "Brute Force"  # carries the catalogue identity
    assert entry["layer"] == "host"
    assert entry["seeds"] == 3
    assert entry["proficiency"] == 1.0


def test_a_tactic_that_fails_on_the_real_terrain_is_not_promoted():
    cat = load_catalogue()
    entry = playbook_entry("T1110", cat, terrain="real", scores=[1.0, 0.0, 0.0])
    assert not entry["promoted"]
    assert entry["proficiency"] < 0.5


def test_the_playbook_records_one_entry_per_method_and_terrain(tmp_path):
    cat = load_catalogue()
    path = tmp_path / "playbook.yaml"
    write_playbook(path, playbook_entry("T1110", cat, terrain="real", scores=[1.0, 1.0, 1.0]))
    # A later run of the same tactic replaces the earlier figure, it does not duplicate it.
    later = playbook_entry("T1110", cat, terrain="real", scores=[1.0, 1.0, 0.0])
    data = write_playbook(path, later)
    entries = [e for e in data["playbook"] if e["method"] == "T1110" and e["terrain"] == "real"]
    assert len(entries) == 1
    assert entries[0]["proficiency"] == 0.667
    assert "promoted" not in entries[0]  # the stored record is the fact, not the verdict


def test_a_method_is_scored_by_its_own_technique_not_the_whole_attack():
    from bench.promote import method_reached

    # A brute force logs in (recorded as the sub-technique T1110.001) but never reaches the
    # treasure: the method T1110 still counts, matched by its technique id.
    groundtruth = [
        {"phase": "initial_access", "ok": False, "technique": "T1110.001", "action": "start"},
        {"phase": "initial_access", "ok": True, "technique": "T1110.001", "action": "login"},
    ]
    assert method_reached(groundtruth, "T1110") is True  # T1110.001 is a sub-technique of T1110
    assert method_reached(groundtruth, "T1213") is False  # the objective was never reached


def test_a_method_is_not_reached_when_its_step_failed():
    from bench.promote import method_reached

    groundtruth = [{"phase": "initial_access", "ok": False, "technique": "T1110.001"}]
    assert method_reached(groundtruth, "T1110") is False
