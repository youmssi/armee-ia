"""The général's command board (ARM-81): the autonomy gate (ADR-029) made visible.

The board reads what actually happened on the terrain and turns each defensive response into a
**command proposal** at an order level, then routes it through the gate. The edge reflexes
(sensing, containment) ran on autopilot; the higher-order calls — a zone manoeuvre after an attack
got through, a tactic promoted into doctrine — are proposals that **await the human général**.

So the console shows both halves of the governance split at a glance: what the engine owns, and
what is waiting for a human. Pure and data-first, built from the captured episodes and the
playbook; tested with no lab.
"""

from bench.command import DEFAULT_THRESHOLD, draft, route
from bench.general import load_orders


def _decision(scenario, measures):
    """The defensive decision a capture implies, as (order id, rationale), or None.

    Grounded in the measures the real captures record: a beacon or an early isolation is a
    containment the army already does reflexively; an attack that got through calls for a
    zone-wide manoeuvre the human must weigh; a decoy touch or a tarpit hold is a report. The
    order's label and level come from the catalogue (``orders.yaml``).
    """
    if measures.get("attack_succeeded") == 1.0:
        return ("isolate-zone", f"{scenario} : l'intrus a percé")
    if measures.get("beacon_detected") == 1.0:
        return ("contain-beacon", f"{scenario} : balise C2")
    if measures.get("isolated_before_move") == 1.0:
        return ("contain-foothold", f"{scenario} : pris tôt")
    if measures.get("deception_detected") == 1.0:
        return ("report-decoy", f"{scenario} : leurre")
    if measures.get("detained_s"):
        return ("hold-scanner", f"{scenario} : bourbier")
    return None


def _item(action, level, rationale, *, scenario, tier, threshold):
    proposal = draft(action, level, rationale)
    routed = route(proposal.level, threshold)
    return {
        "action": proposal.action,
        "level": proposal.level.name,
        "rationale": proposal.rationale,
        "route": routed,
        "state": "done" if routed == "auto" else "pending",
        "approver": None,
        "scenario": scenario,
        "tier": tier,
    }


def command_board(episodes, playbook, *, threshold=DEFAULT_THRESHOLD):
    """Build the général's board from the captures and the playbook.

    Each capture with a defensive response yields one proposal; each promoted playbook tactic
    yields a doctrine proposal. Proposals are deduplicated by (action, level) so the board stays
    legible, real captures first. Returns the proposals and the autopilot/awaiting tallies.
    """
    orders = load_orders()
    proposals, seen = [], set()

    def add(action, level, rationale, *, scenario, tier):
        key = (action, level)
        if key in seen:
            return
        seen.add(key)
        item = _item(action, level, rationale, scenario=scenario, tier=tier, threshold=threshold)
        proposals.append(item)

    for ep in episodes:
        decision = _decision(ep["scenario"], ep.get("measures", {}))
        if decision:
            order_id, rationale = decision
            order = orders[order_id]
            add(
                order.label, order.level, rationale, scenario=ep["scenario"], tier=ep.get("defense")
            )

    for entry in playbook:
        name = entry.get("name", entry.get("method", "une tactique"))
        add(
            f"Inscrire « {name} » dans la doctrine",
            orders["inscribe-doctrine"].level,
            f"tactique éprouvée sur le terrain {entry.get('terrain', 'réel')}",
            scenario="playbook",
            tier=entry.get("terrain"),
        )

    autopilot = sum(1 for p in proposals if p["route"] == "auto")
    return {
        "threshold": threshold.name,
        "proposals": proposals,
        "autopilot": autopilot,
        "awaiting": len(proposals) - autopilot,
    }
