"""The console's committed competency snapshot must match what the doctrine files generate: a drift
guard (ARM-29), like the lab topology. `python -m bench console-data` refreshes it.
"""

from bench.console_data import SNAPSHOT_PATH, build_snapshot, render_snapshot


def test_the_committed_snapshot_is_up_to_date():
    assert SNAPSHOT_PATH.read_text(encoding="utf-8") == render_snapshot(), (
        "competency.snapshot.json is stale — run `python -m bench console-data`"
    )


def test_the_snapshot_carries_the_whole_competency_state():
    snap = build_snapshot()
    assert {m["id"] for m in snap["catalogue"]} >= {"T1046", "T1110", "T1213"}
    assert any(p["method"] == "T1110" and p["terrain"] == "real" for p in snap["playbook"])
    assert [r["rank"] for r in snap["roster"]] == ["soldat", "colonel", "elite"]
    assert snap["assault"]["covered"]
    # the exfil objective escalates its pivot to the elite.
    pivot = next(s for s in snap["assault"]["steps"] if s["method"] == "T1090.001")
    assert pivot["rank"] == "elite" and pivot["escalated"]
    # the defender side is mirrored in too.
    assert {d["id"] for d in snap["defense"]} >= {"D-COUPE-FEU", "D-LEURRE", "D-EPUISER"}
    # per-tier grades: the no-defence tier is never credited with a posture it did not demonstrate.
    tiers = {g["tier"]: g["scores"] for g in snap["defenseGrades"]}
    assert all(v == 0.0 for v in tiers["none"].values())
    assert tiers["reference"].get("D-ALERTE") == 1.0
    # the exploration proposers: (a)/(b) are deterministic and promoted, (c) is the live tier.
    props = {p["id"]: p for p in snap["exploration"]}
    assert props["a"]["discovered"] == "password=hunter2" and props["a"]["promoted"] is True
    assert "T1213" in props["b"]["discovered"] and props["b"]["promoted"] is True
    assert props["c"]["promoted"] is None
    # the self-improvement campaign: the soldier closes its T1213 gap by training the chain.
    camp = snap["campaign"]
    assert camp["unit"] == "soldat" and camp["objective"] == "T1213"
    assert set(camp["gapsBefore"]) == {"T1090.001", "T1552.001", "T1213"}
    assert camp["gapsAfter"] == [] and camp["covered"] and camp["source"] == "search"


def test_vanguard_covers_the_whole_catalogue_from_the_real_captures():
    # ARM-64: vanguard's real captures (caldera pivot + decoy + tarpit) now demonstrate every
    # posture, so its breadth-aware coverage (ARM-63) saturates, while reference — which fields no
    # containment guard — still lacks D-COUPE-FEU and keeps headroom below 1.0.
    snap = build_snapshot()
    all_methods = {m["id"] for m in snap["defense"]}
    grades = {g["tier"]: g for g in snap["defenseGrades"]}
    vanguard_held = {mid for mid, v in grades["vanguard"]["scores"].items() if v > 0}
    assert vanguard_held == all_methods  # every posture of the catalogue, fielded for real
    reference_held = {mid for mid, v in grades["reference"]["scores"].items() if v > 0}
    assert "D-COUPE-FEU" not in reference_held
    # vanguard fields more postures than reference, so it covers more and is the more robust tier
    # (its one sub-1.0 posture is exhaustion, graded on magnitude since ARM-65).
    assert grades["vanguard"]["coverage"] > grades["reference"]["coverage"]
    assert grades["vanguard"]["robustness"] > grades["reference"]["robustness"] > 0.0
