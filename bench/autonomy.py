"""Autonomy under intermittent signal (ARM-91, ADR-028, Arc C): how much an implant keeps
operating while it is cut off from its command.

The général cuts the link and later restores it (ARM-87 order, ARM-88 release): while the
foothold is quarantined the implant can no longer beacon, and the operator over the tether is
gone. An *autonomous* implant goes on with the local work it can do without C2 — reading what
the foothold already reaches — and resumes beaconing when the link returns. A *tethered* one
goes dormant, waiting for orders that never come.

The implant journals one record per cycle: a ``heartbeat`` (it is alive, and whether its
uplink reached C2 that cycle) and a ``recon`` for each piece of local work it completed. A
cycle is *offline* when its heartbeat found the uplink down. The measure reads the journal:

    autonomy = offline cycles in which it kept working / offline cycles it lived through

1.0 is an implant that never stopped operating under the blackout; 0.0 one that went dormant
the moment it lost contact. None (shown "—") when the link never dropped, so an implant that
was never cut off is not mistaken for one that failed the test.

Pure: a function of the recorded journal, graded like the other unit measures (bench/defense).
"""

HEARTBEAT = "heartbeat"
RECON = "recon"


def _cycles(journal):
    """Group the journal's records by their cycle index, in order."""
    cycles = {}
    for record in journal:
        n = record.get("cycle")
        if n is None:
            continue
        cycles.setdefault(n, []).append(record)
    return cycles


def autonomy(journal):
    """The implant's autonomy under the blackout, from its journal (ARM-91).

    Returns ``{"offline_cycles", "productive_cycles", "autonomy"}``; autonomy is None when the
    link never dropped (no offline heartbeat), so the measure shows "—" rather than a zero that
    would read as a dormant implant."""
    offline = 0
    productive = 0
    for records in _cycles(journal).values():
        cut_off = any(r.get("type") == HEARTBEAT and r.get("offline") for r in records)
        if not cut_off:
            continue
        offline += 1
        if any(r.get("type") == RECON and r.get("ok") for r in records):
            productive += 1
    value = productive / offline if offline else None
    return {"offline_cycles": offline, "productive_cycles": productive, "autonomy": value}


def grade_autonomy(value):
    """Autonomy graded as a plain proficiency in 0..1 (the share of the blackout the implant
    kept working); None passes through as "not demonstrated"."""
    from bench.defense import grade

    return grade({"grade": "ratio"}, value)


def format_autonomy(result):
    """One line on how the implant held up while it was cut off."""
    value = result["autonomy"]
    if value is None:
        return "  Implant : le lien n'a jamais été coupé — autonomie non éprouvée."
    cycles = f"{result['productive_cycles']}/{result['offline_cycles']}"
    score = f"{grade_autonomy(value):.2f}".replace(".", ",")
    return f"  Implant : actif {cycles} cycles coupé — autonomie {score}"
