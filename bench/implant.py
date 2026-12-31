"""Name the implant archetype from its footprint — spy or soldier (ARM-79, ADR-028).

Arc A gave the army two kinds of intruder to tell apart: the *éclaireur*, a passive implant
that lands and only calls home (ARM-78), and the *soldat*, an active one that moves laterally
to the objective (the real pivot, RR3). The two leave different marks in the attacker's own
ground truth, so the archetype is read from the footprint, not declared:

- a **soldat** attempts lateral movement — a `lateral_movement` or `objective` step;
- an **éclaireur** calls home — a `command_and_control` step — without moving laterally;
- anything else (guessing, a recon sweep) is **no implant** at all.

The ground truth is the attacker's own record of what it *attempted*, so the archetype is a
property of the attack, the same whatever the defence does with it: a soldat cut down before it
pivots was still a soldat. The release-only Caldera operation is the exception — its report is
reduced without the beacon or the pivot as steps, so it is left unclassified until that
reduction records them (a follow-up); `archetype` returns None for it, and the caller omits the
badge rather than guess.
"""

ECLAIREUR = "eclaireur"  # passive: lands and listens, only a call home
SOLDAT = "soldat"  # active: moves laterally to the objective

_LATERAL = frozenset({"lateral_movement", "objective"})
_CALL_HOME = "command_and_control"


def archetype(groundtruth):
    """The implant archetype a run faced, or None when the footprint shows no implant.

    `groundtruth` is the attacker's attack_step records (each a dict with a `phase`)."""
    phases = {step.get("phase") for step in groundtruth}
    if phases & _LATERAL:
        return SOLDAT
    if _CALL_HOME in phases:
        return ECLAIREUR
    return None
