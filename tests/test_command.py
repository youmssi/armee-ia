"""The human-on-the-loop command gate (ARM-75, ADR-029).

The AI drafts a strategy on the général's request; a human decides. Below the autonomy
threshold the engine acts alone (the edge reflexes stay autonomous); at or above it, the action
escalates to the human and does not run until approved. Deterministic and auditable: the AI's
say-so alone never authorises an escalated action.
"""

import pytest

from bench.command import (
    AUTO,
    DEFAULT_THRESHOLD,
    ESCALATE,
    OrderLevel,
    approve,
    draft,
    may_run,
    reject,
    route,
)


def test_below_the_threshold_the_engine_acts_alone_at_or_above_it_escalates():
    # The guard's reflex (contain one foothold) and pure sensing stay on autopilot; a zone-wide
    # manoeuvre or a doctrine change escalates to the human.
    assert route(OrderLevel.OBSERVE) == AUTO
    assert route(OrderLevel.CONTAIN) == AUTO
    assert route(OrderLevel.MANEUVER) == ESCALATE
    assert route(OrderLevel.DOCTRINE) == ESCALATE
    # The threshold is the first level that requires a human; the default is MANEUVER.
    assert DEFAULT_THRESHOLD == OrderLevel.MANEUVER


def test_a_drafted_proposal_starts_pending_and_names_no_approver():
    proposal = draft("isolate the office zone", OrderLevel.MANEUVER, "a beacon widened to ws1")
    assert proposal.state == "pending"
    assert proposal.approver is None


def test_an_escalated_action_does_not_run_until_a_human_approves():
    proposal = draft("isolate the office zone", OrderLevel.MANEUVER, "a beacon widened to ws1")
    assert may_run(proposal) is False  # pending, above the threshold
    approve(proposal, "general-vincent")
    assert proposal.state == "approved"
    assert proposal.approver == "general-vincent"
    assert may_run(proposal) is True


def test_an_autopilot_action_runs_without_approval():
    proposal = draft("contain ws2", OrderLevel.CONTAIN, "foothold on the pivot")
    assert may_run(proposal) is True
    # It is still logged as an autopilot decision, not a human one.
    assert proposal.approver is None


def test_the_ai_can_never_approve_its_own_draft():
    proposal = draft("rewrite the playbook", OrderLevel.DOCTRINE, "a new tactic held on 5 seeds")
    for machine in ("engine", "ai", "autopilot"):
        with pytest.raises(ValueError):
            approve(proposal, machine)
    assert proposal.state == "pending"
    assert may_run(proposal) is False  # the AI's say-so alone never authorises it


def test_a_rejected_action_never_runs():
    proposal = draft("isolate the vault zone", OrderLevel.MANEUVER, "unconfirmed probe")
    reject(proposal, "general-vincent", "treasure still intact, too costly")
    assert proposal.state == "rejected"
    assert proposal.approver == "general-vincent"
    assert proposal.note == "treasure still intact, too costly"
    assert may_run(proposal) is False


def test_the_threshold_is_configurable():
    # A général who trusts the engine more lifts the threshold: a manoeuvre then runs alone.
    proposal = draft("set a decoy in the dmz", OrderLevel.MANEUVER, "recon on the edge")
    assert may_run(proposal, threshold=OrderLevel.DOCTRINE) is True
    # And one who trusts it less lowers it: even a containment escalates.
    contain = draft("contain ws2", OrderLevel.CONTAIN, "foothold on the pivot")
    assert may_run(contain, threshold=OrderLevel.CONTAIN) is False
