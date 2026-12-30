"""Escalation soldier -> elite (ADR-023): who covers which method of an assault. Pure."""

from pathlib import Path

from bench.catalogue import load_catalogue
from bench.escalation import assault, load_roster
from bench.explore import required_methods

ROSTER = Path(__file__).resolve().parent.parent / "bench" / "roster.yaml"


def test_the_roster_loads_lowest_rank_first_with_its_baseline():
    roster = load_roster(ROSTER)
    assert [u.unit for u in roster] == ["soldat", "colonel", "elite"]
    assert roster[0].masters("T1046") and roster[0].masters("T1110")
    assert not roster[0].masters("T1213")  # the soldier does not master exfiltration
    assert roster[-1].masters("T1213")  # the elite does


def test_an_assault_escalates_the_hard_methods_to_the_elite():
    cat = load_catalogue()
    roster = load_roster(ROSTER)
    required = sorted(required_methods(cat, "T1213"))  # pivot, creds, exfil
    result = assault(required, roster)
    assert result["covered"]
    # the credential read is handled at colonel level; the pivot and exfil escalate to the elite.
    escalated = dict(result["escalations"])
    assert escalated["T1552.001"] == "colonel"
    assert escalated["T1090.001"] == "elite"
    assert escalated["T1213"] == "elite"


def test_a_method_no_rank_masters_is_a_gap():
    roster = load_roster(ROSTER)
    result = assault(["T1046", "T9999"], roster)  # T9999 is mastered by nobody
    assert not result["covered"]
    assert result["uncovered"] == ["T9999"]
    assert result["assignments"]["T1046"] == "soldat"  # the soldier handles the baseline alone


def test_the_soldier_handles_the_baseline_without_escalating():
    roster = load_roster(ROSTER)
    result = assault(["T1046", "T1110"], roster)
    assert result["escalations"] == []  # nothing escalated: the soldier masters its baseline
    assert result["covered"]
