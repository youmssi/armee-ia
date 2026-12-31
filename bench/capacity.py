"""Information capacity (ARM-92, ADR-028, Arc C): how much an implant stores and carries out
across a command blackout.

Its sibling measure, autonomy (bench/autonomy.py), asks whether the implant kept *working*
while it was cut off. This one asks how much that work was worth: an implant cut off from its
command cannot send what it gathers, so it stores it on the foothold and carries it out when
the link returns (store-and-forward, the ground Arc D's fusion later builds on, ARM-77).

Each offline cycle the implant records the `haul` it gathered; on reconnection it records a
`carry` with the total it brought out. The measure reads the journal:

    capacity = records carried out across the blackout

0 is an implant that gathered nothing, or that never got to carry it out; a larger haul carried
through scores higher. None (shown "—") when the link never dropped, so an implant that was
never cut off is not read as one that carried nothing.

Pure: a function of the recorded journal, graded like the other unit measures (bench/defense).
"""

CARRY = "carry"
RECON = "recon"
HEARTBEAT = "heartbeat"


def information_capacity(journal):
    """The implant's information capacity across the blackout, from its journal (ARM-92).

    Returns ``{"gathered_offline", "carried", "capacity"}``; capacity is None when the link
    never dropped (no offline heartbeat), so the measure shows "—" rather than a zero that
    would read as an implant that carried nothing."""
    cut_off = any(r.get("type") == HEARTBEAT and r.get("offline") for r in journal)
    gathered = sum(r.get("haul", 0) for r in journal if r.get("type") == RECON and r.get("offline"))
    carried = sum(r.get("carried", 0) for r in journal if r.get("type") == CARRY)
    value = carried if cut_off else None
    return {"gathered_offline": gathered, "carried": carried, "capacity": value}


def grade_capacity(value, *, budget):
    """Capacity graded on magnitude, like the tarpit's hold (ARM-65): a saturating curve, 0.5 at
    ``budget`` records carried, climbing with diminishing returns. None passes through."""
    from bench.defense import grade

    return grade({"grade": "scaled", "budget": budget}, value)


def format_capacity(result, *, budget):
    """One line on how much the implant carried out across the blackout."""
    value = result["capacity"]
    if value is None:
        return "  Implant : le lien n'a jamais été coupé — capacité non éprouvée."
    score = f"{grade_capacity(value, budget=budget):.2f}".replace(".", ",")
    return (
        f"  Implant : {result['carried']} enregistrements emportés "
        f"(récoltés coupé : {result['gathered_offline']}) — capacité {score}"
    )
