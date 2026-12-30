"""Stream a captured episode to hq as a live run (ADR-025).

A bench episode is a run captured whole. hq's live surface wants the same events
arriving one by one, at the cadence they really happened, so the console can watch
a run unfold. `emit_episode` walks an episode's events in time order and hands each
to a caller-supplied `post`, sleeping the real gap between them (scaled by `speed`,
capped so a long quiet stretch does not stall a demo), then calls `finish`. It is
pure — the transport and the clock are injected — so it is tested without a server.
"""

import time


def run_id(episode):
    """The run id hq should use for this episode — the same identity the console's
    episodeId builds, so a live run and its captured replay line up."""
    prefix = "real-" if episode.get("terrain") == "real" else ""
    return f"{prefix}{episode['defense']}-{episode['scenario']}"


def emit_episode(episode, post, finish, *, speed=1.0, sleep=time.sleep, max_gap=2.0):
    """Emit every event of `episode` in timeline order, then finish the run.

    `post(event)` ships one event; `finish()` closes the run. Between two events it
    sleeps their real time gap divided by `speed` (clamped to `max_gap` seconds).
    Returns the number of events emitted.
    """
    events = sorted(episode["events"], key=lambda e: e.get("ts", 0.0))
    prev = None
    for event in events:
        ts = event.get("ts", 0.0)
        if prev is not None and speed > 0:
            gap = (ts - prev) / speed
            if gap > 0:
                sleep(min(gap, max_gap))
        post(event)
        prev = ts
    finish()
    return len(events)
