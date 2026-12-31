"""The général's command gate (ADR-029): human-on-the-loop, deterministic, auditable.

The AI is an advisor. It *drafts* a strategy proposal on the général's request, but it never
decides to run it above the autonomy threshold — a human does. This module is the governance
backbone of Arc B (ADR-028): it reuses the reason-gated pattern of the adversary chain (ARM-51)
on the command side.

An **order level** ranks an action by how consequential it is, grounded in the army's own
hierarchy, least to most:

- ``OBSERVE``  — sensing and reporting only; changes no state.
- ``CONTAIN``  — isolate a single compromised foothold; the reflex the guard already does on its
  own, in under a second (ADR-011/012).
- ``MANEUVER`` — a zone-wide or multi-host action: isolate a zone, set decoys.
- ``DOCTRINE`` — change the durable playbook the whole army trains on (``promote.py``).

The **autonomy threshold** is the first order level that requires a human. Below it the engine
acts alone (the edge reflexes stay autonomous); at or above it the action escalates to the human
général and does not run until approved. The default is ``MANEUVER``: observing and containing
stay on autopilot, while manoeuvres and doctrine changes are a human's call.

Pure and in-memory, so it is tested with no lab. A later story wires it to hq's roll-up and the
console.
"""

from dataclasses import dataclass
from enum import IntEnum

AUTO = "auto"
ESCALATE = "escalate"

#: Approver ids that are the machine, never a human — they can never approve an escalated action.
_MACHINES = frozenset({"engine", "ai", "autopilot"})


class OrderLevel(IntEnum):
    """How consequential an action is, least to most (see the module docstring)."""

    OBSERVE = 0
    CONTAIN = 1
    MANEUVER = 2
    DOCTRINE = 3


#: The first order level that requires a human. Below it, autopilot; at or above it, escalate.
DEFAULT_THRESHOLD = OrderLevel.MANEUVER


@dataclass
class Proposal:
    """A strategy the AI drafted on the général's request, and its decision trail.

    ``state`` is ``pending`` until a human ``approve``\\ s or ``reject``\\ s it; ``approver`` and
    ``note`` record who decided and why.
    """

    action: str
    level: OrderLevel
    rationale: str
    state: str = "pending"
    approver: str | None = None
    note: str = ""


def route(level, threshold=DEFAULT_THRESHOLD):
    """Where an action of this order level goes: ``AUTO`` below the threshold, else ``ESCALATE``.

    Deterministic — the decision depends only on the level and the threshold, never on the AI.
    """
    return AUTO if level < threshold else ESCALATE


def draft(action, level, rationale):
    """The AI drafts a proposal on the général's request. It always starts ``pending`` with no
    approver: drafting is advising, never deciding."""
    return Proposal(action=action, level=OrderLevel(level), rationale=rationale)


def may_run(proposal, threshold=DEFAULT_THRESHOLD):
    """Whether this action may run now. Deterministic governance rule: an action runs only if it
    is below the autonomy threshold (autopilot) or a human has approved it. A pending or rejected
    escalated action never runs — the AI's say-so alone is not authority."""
    if route(proposal.level, threshold) == AUTO:
        return True
    return proposal.state == "approved"


def approve(proposal, approver):
    """A human général approves an escalated proposal, on the record.

    ``approver`` must identify a human: the machine ids (the engine, the AI, the autopilot) are
    refused, so the AI can never approve its own draft.
    """
    if not approver or approver in _MACHINES:
        raise ValueError(f"not a human approver: {approver!r}")
    proposal.state = "approved"
    proposal.approver = approver
    return proposal


def reject(proposal, approver, reason):
    """A human général rejects an escalated proposal, recording who and why."""
    if not approver or approver in _MACHINES:
        raise ValueError(f"not a human approver: {approver!r}")
    proposal.state = "rejected"
    proposal.approver = approver
    proposal.note = reason
    return proposal
