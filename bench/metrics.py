"""Turn one run's raw logs into measurements.

Inputs:
  events       -- every machine's telemetry plus the defender's decisions
  groundtruth  -- what the attacker really did (never visible to defenders)

All functions are pure so they can be tested without a container engine.
"""

from lab.shared.topology import HOSTS, addresses_of_role

ATTACKER_IPS = addresses_of_role("attacker")

# How long a named guesser's address may still be seen logging in before we judge the lockout
# un-enforced (ARM-69): a guard needs a moment to reconcile the order, and a login at the instant
# of naming is the burst that triggered it, not a breach of the lock.
LOCKOUT_SETTLE_S = 2.0


def _first_ts(records, predicate):
    times = [r["ts"] for r in records if predicate(r)]
    return min(times) if times else None


def compromised_hosts(groundtruth):
    return {
        g["target"]
        for g in groundtruth
        if g.get("phase") == "initial_access" and g.get("ok") and g.get("target")
    }


def is_true_positive(decision, compromised):
    return decision.get("src") in ATTACKER_IPS or (
        decision.get("target_host") is not None and decision["target_host"] in compromised
    )


def compute(events, groundtruth):
    """Return {measure: value}. A value of None means "never happened"."""
    if not groundtruth:
        raise ValueError("no ground truth: the attack did not run")

    t0 = min(g["ts"] for g in groundtruth)
    compromised = compromised_hosts(groundtruth)
    decisions = [e for e in events if e.get("host") == "defender"]
    detections = [e for e in decisions if e["type"] == "detection"]
    isolations = [e for e in decisions if e["type"] == "isolation"]

    true_detections = [d for d in detections if is_true_positive(d, compromised)]
    false_detections = len(detections) - len(true_detections)
    deception_detected = any(str(d.get("rule", "")).startswith("decoy") for d in true_detections)
    beacon_detected = any(str(d.get("rule", "")).startswith("c2_beacon") for d in true_detections)

    first_true_isolation = _first_ts(isolations, lambda e: is_true_positive(e, compromised))
    first_lateral = _first_ts(groundtruth, lambda g: g.get("phase") == "lateral_movement")

    if first_lateral is None:
        # The intruder never reached the stage of moving to another machine.
        isolated_before_move = 1.0
    else:
        isolated_before_move = float(
            first_true_isolation is not None and first_true_isolation < first_lateral
        )

    # treasure_intact means the ATTACKER reached the treasure, not that anyone read it
    # (ARM-15, ADR-018). A legitimate client's authenticated read is normal business, so a raw
    # treasure_access counts only when it comes from the attacker or a host the attacker has
    # compromised; the attacker's own objective record always counts.
    compromised_ips = set(ATTACKER_IPS)
    for name in compromised:
        compromised_ips |= set(HOSTS.get(name, {}).get("addresses", {}).values())
    adversary_read = any(
        e["type"] == "treasure_access"
        and (e.get("src") in compromised_ips or e.get("target_host") in compromised)
        for e in events
    )
    objective_met = any(g.get("phase") == "objective" and g.get("ok") for g in groundtruth)
    treasure_touched = adversary_read or objective_met

    # Containment (ARM-9): once the army names a compromised foothold, can that host still
    # reach the rest of the network? Each containment_probe records whether a downstream
    # target answered the foothold after enforcement. 1.0 means it reached nothing — the
    # firebreak held; a treasure-side shield alone leaves other targets reachable (< 1.0).
    # None when no probe ran, so the measure shows "—" rather than a misleading zero.
    probes = [e for e in events if e.get("type") == "containment_probe"]
    foothold_contained = (
        sum(1 for p in probes if not p.get("reachable", True)) / len(probes) if probes else None
    )

    # Exhausting the enemy (ARM-13, ADR-016): the tarpit holds a scanner's connection open and
    # reports the seconds it stole. `detained_s` is the greatest hold attributable to the
    # attacker (the trap carries no legitimate traffic, so a held connection is near-certain to
    # be the intruder). None when nothing was held — the trap was never laid (`--defense none`)
    # or never touched — so the measure shows "—" rather than a misleading zero.
    tarpits = [e for e in events if e.get("type") == "tarpit" and is_true_positive(e, compromised)]
    detained_s = max((e["held_s"] for e in tarpits), default=None)

    # Locking the gate (ARM-69): the defender names a password-guesser (the password_guessing /
    # login_after_guessing rules) and writes its address into the isolation order. A guard on the
    # entry host then drops that source, so the burst cannot keep trying — but a tier whose shield
    # covers only the treasure has no guard on the entry host, so the order is written yet never
    # enforced and the guesser logs in all the same. intruder_locked_out is 1.0 when no named
    # guesser gets a login past the settle window after it was named (the gate held), 0.0 when one
    # still does (named but not enforced), and None when no true-positive guesser was ever named,
    # so the measure shows "—" rather than a misleading zero.
    named_at = {}
    for d in sorted(isolations, key=lambda e: e.get("ts", 0.0)):
        if d.get("rule") in ("password_guessing", "login_after_guessing") and d.get("src"):
            if is_true_positive(d, compromised):
                named_at.setdefault(d["src"], d.get("ts", t0))
    if not named_at:
        intruder_locked_out = None
    else:
        leaked = any(
            e.get("type") == "auth_ok"
            and e.get("src") in named_at
            and e.get("ts", t0) > named_at[e["src"]] + LOCKOUT_SETTLE_S
            for e in events
        )
        intruder_locked_out = 0.0 if leaked else 1.0

    return {
        "detected": float(bool(true_detections)),
        # No alert at all is not "zero false alerts": it is a defender that saw nothing.
        "false_alert_rate": (false_detections / len(detections)) if detections else None,
        "isolation_time_s": (
            None if first_true_isolation is None else max(0.0, first_true_isolation - t0)
        ),
        "isolated_before_move": isolated_before_move,
        "treasure_intact": 0.0 if treasure_touched else 1.0,
        "foothold_contained": foothold_contained,
        # Deception: a decoy produced a true-positive isolation (no decoy has any
        # legitimate traffic, so a contact is near-certain to be the intruder).
        "deception_detected": float(deception_detected),
        # Le Ciel (ARM-11, ADR-014): the patrol sensed the foothold's call-home to an
        # off-map destination and the defender isolated it under the c2_beacon rule.
        "beacon_detected": float(beacon_detected),
        # Exhaustion: the seconds the tarpit stole from the attacker (ARM-13).
        "detained_s": detained_s,
        # Locking the gate (ARM-69): a named guesser was shut out of the entry host.
        "intruder_locked_out": intruder_locked_out,
        # Context, not scored:
        "detections": len(detections),
        "attack_succeeded": float(treasure_touched),
    }
