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
    # reference holds deception on every ground. But the passive spy (ARM-78) is a recruit-level
    # ground where it raises no alarm at all — a quiet valid login it never sees — and difficulty
    # weighting (ARM-70) does not forgive a recruit defeat, so its worst-case alerting collapses to
    # zero. Its pivot defeat is on a recruit ground, so containment stays 0 too.
    assert tiers["reference"].get("D-LEURRE") == 1.0
    assert tiers["reference"].get("D-ALERTE") == 0.0
    assert tiers["reference"].get("D-CHASSE") == 0.0
    # ARM-71 invariant on the real captures: every score carries its provenance, a structural gap is
    # exactly a zero (an absence, never a softened score), and no score escapes [0, 1].
    for g in snap["defenseGrades"]:
        assert set(g["worst"]) == set(g["scores"])
        for mid, score in g["scores"].items():
            assert 0.0 <= score <= 1.0
            if g["worst"][mid]["structural"]:
                assert score == 0.0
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


def test_the_sentinel_alone_fields_the_whole_catalogue_including_beacon_sensing():
    # ARM-66/ARM-78: beacon sensing (D-CIEL) is a posture only the sentinel's patrol fields, so it
    # alone hears the implant call home and covers the whole catalogue. The passive spy (ARM-78)
    # sharpens this: it is a quiet intruder every tier faces, and a tier without a patrol neither
    # hears the beacon (D-CIEL) nor raises any alarm (D-ALERTE) against it. So the silent spy costs
    # the vanguard both postures at worst case, and only the sentinel's alerting survives it.
    snap = build_snapshot()
    all_methods = {m["id"] for m in snap["defense"]}
    grades = {g["tier"]: g for g in snap["defenseGrades"]}
    held = {t: {mid for mid, v in g["scores"].items() if v > 0} for t, g in grades.items()}
    # The sentinel is the only tier that senses the beacon, and it covers everything.
    assert held["sentinel"] == all_methods
    assert "D-CIEL" not in held["vanguard"] and "D-CIEL" not in held["reference"]
    # The silent spy defeats the vanguard's alerting too: it fields every posture but those two.
    assert held["vanguard"] == all_methods - {"D-CIEL", "D-ALERTE"}
    assert "D-COUPE-FEU" not in held["reference"]
    # Breadth widens with each tier, so coverage and robustness rise none < reference < vanguard
    # < sentinel — the catalogue grew, so no tier below the sentinel saturates (headroom reopens).
    cov = {t: g["coverage"] for t, g in grades.items()}
    rob = {t: g["robustness"] for t, g in grades.items()}
    assert cov["sentinel"] > cov["vanguard"] > cov["reference"] > 0.0
    assert rob["sentinel"] > rob["vanguard"] > rob["reference"] > 0.0


def test_speed_posture_tells_the_sentinel_from_the_vanguard():
    # ARM-67/68 ("distinguer des gains serrés" on the time axis): the sentinel isolates the stealthy
    # pivot in a fraction of a second (it heard the beacon); the vanguard takes tens of seconds.
    # Under the worst-case rule (ARM-68) speed is graded on every ground that isolates, so the slow
    # pivot run is a tier's worst and the sentinel scores far above the vanguard.
    snap = build_snapshot()
    grades = {g["tier"]: g for g in snap["defenseGrades"]}
    vitesse = {t: g["scores"].get("D-VITESSE") for t, g in grades.items()}
    # A tier that never isolates is never graded on speed; one that isolates slowly scores low.
    assert vitesse["none"] is None
    assert vitesse["sentinel"] > 0.5 > vitesse["vanguard"] > 0.0
    # The sentinel's prompt response beats the reference's slow one too.
    assert vitesse["sentinel"] > vitesse["reference"] > 0.0


def test_locking_the_gate_separates_naming_a_guesser_from_enforcing_the_lock():
    # ARM-69: the ninth posture (D-VERROU) scores whether a named password-guesser was actually
    # shut out of the entry host. The reference names it but has no guard there to enforce the
    # lock, so the guesser logs in anyway (0.0); the guard mesh of the vanguard and the sentinel
    # drops the source and shuts the gate (1.0). A tier with no defender never names one (—).
    snap = build_snapshot()
    grades = {g["tier"]: g for g in snap["defenseGrades"]}
    verrou = {t: g["scores"].get("D-VERROU") for t, g in grades.items()}
    assert verrou["none"] is None
    assert verrou["reference"] == 0.0
    assert verrou["vanguard"] == 1.0 and verrou["sentinel"] == 1.0
