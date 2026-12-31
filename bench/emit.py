"""Stream a captured episode to hq as a live run (ADR-025).

A bench episode is a run captured whole. hq's live surface wants the same events
arriving one by one, at the cadence they really happened, so the console can watch
a run unfold. `emit_episode` walks an episode's events in time order and hands each
to a caller-supplied `post`, sleeping the real gap between them (scaled by `speed`,
capped so a long quiet stretch does not stall a demo), then calls `finish`. It is
pure — the transport and the clock are injected — so it is tested without a server.
"""

import time

from bench.implant import archetype


def run_id(episode):
    """The run id hq should use for this episode — the same identity the console's
    episodeId builds, so a live run and its captured replay line up."""
    prefix = "real-" if episode.get("terrain") == "real" else ""
    return f"{prefix}{episode['defense']}-{episode['scenario']}"


def finish_payload(episode):
    """What hq records when the run finishes: its outcome measures (treasure_intact, detected,
    ...) and the intruder's archetype (ARM-79), named here from the attacker's footprint so hq's
    fleet view can count the runs by whom they faced (ARM-89)."""
    return {
        "measures": episode.get("measures", {}),
        "archetype": archetype(episode.get("groundtruth", []), episode.get("intent")),
    }


def emit_episode(episode, post, finish, *, speed=1.0, sleep=time.sleep, max_gap=2.0):
    """Emit the whole run timeline in order, then finish the run.

    The timeline is the episode's telemetry events *and* its ground truth (the
    attacker's own `attack_step` records), merged by timestamp — so a live consumer
    knows which hosts the attacker actually took, exactly as the replay does from the
    captured episode. `post(record)` ships one record; `finish()` closes the run.
    Between two records it sleeps their real time gap divided by `speed` (clamped to
    `max_gap` seconds). Returns the number of records emitted.
    """
    records = sorted(
        [*episode.get("events", []), *episode.get("groundtruth", [])],
        key=lambda r: r.get("ts", 0.0),
    )
    prev = None
    for record in records:
        ts = record.get("ts", 0.0)
        if prev is not None and speed > 0:
            gap = (ts - prev) / speed
            if gap > 0:
                sleep(min(gap, max_gap))
        post(record)
        prev = ts
    finish()
    return len(records)
