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
pivots was still a soldat. The release-only Caldera operation is evicted under defence before
its pivot runs, so its footprint alone holds no move. By the owner's rule (ARM-90) such an
intruder is classed by its plan: the adversary profile's planned phases (the episode's
`intent`) count with what it attempted.
"""

ECLAIREUR = "eclaireur"  # passive: lands and listens, only a call home
SOLDAT = "soldat"  # active: moves laterally to the objective

_LATERAL = frozenset({"lateral_movement", "objective"})
_CALL_HOME = "command_and_control"


def archetype(groundtruth, intent=None):
    """The implant archetype a run faced, or None when the footprint shows no implant.

    `groundtruth` is the attacker's attack_step records (each a dict with a `phase`); `intent`
    is the attack's planned phases when it has a plan (a Caldera adversary, ARM-90), so an
    intruder stopped before its planned pivot is still the soldier it set out to be."""
    phases = {step.get("phase") for step in groundtruth} | set(intent or [])
    if phases & _LATERAL:
        return SOLDAT
    if _CALL_HOME in phases:
        return ECLAIREUR
    return None
