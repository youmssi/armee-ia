"""An episode: one run captured whole, so the console can replay it.

A bench run keeps only the scores (results/*.json). To show the attack and the defence unfold
over the terrain, the console needs the run's timeline: the ground truth (what the attacker
really did), every machine's telemetry and the defender's decisions, in order. build_episode
assembles that from the same inputs the metrics read, so an episode never disagrees with the
score it carries. It is pure, so it is tested without a container engine.
"""

import datetime as dt


def _span(records):
    times = [r["ts"] for r in records if "ts" in r]
    return (min(times), max(times)) if times else (0.0, 0.0)


def build_episode(
    scenario, level, defense, seed, events, groundtruth, measures, terrain="synthetic", intent=None
):
    """Assemble one run into a self-contained, replayable episode.

    `terrain` records where the run happened — "synthetic" (the imitation lab) or "real" (the
    real OpenSSH / PostgreSQL / nginx terrain). The console shows it, so a real attack and its
    synthetic rehearsal never read as the same capture. `intent`, when the attack has a plan
    beyond what it attempted (a Caldera adversary profile), lists its planned phases (ARM-90).
    """
    if not groundtruth:
        raise ValueError("no ground truth: the attack did not run")

    events = sorted(events, key=lambda r: r.get("ts", 0.0))
    groundtruth = sorted(groundtruth, key=lambda r: r.get("ts", 0.0))

    gt_start, gt_end = _span(groundtruth)
    ev_start, ev_end = _span(events)
    t0 = min(gt_start, ev_start) if events else gt_start
    end = max(gt_end, ev_end)

    episode = {
        "scenario": scenario,
        "level": level,
        "defense": defense,
        "terrain": terrain,
        "seed": seed,
        "t0": t0,
        "duration_s": round(end - t0, 3),
        "groundtruth": groundtruth,
        "events": events,
        "measures": measures,
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    if intent is not None:
        episode["intent"] = list(intent)
    return episode
