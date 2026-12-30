### ARM-44 — the bench feeds hq: stream a captured episode as a live run

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-43 (hq live surface), ADR-021 (episode)  ·  **Size:** S  ·
**Epic:** hq live stream

#### Why

hq ([ARM-43](ARM-43-hq-live-stream.md)) can stream run events, but nothing feeds it
real ones yet. The bench already captures a run whole as an episode; the producer
side of the epic is to play that episode onto hq's live surface at the cadence it
really happened, so the console can watch a real run unfold.

#### What

- `bench/emit.py`: `emit_episode(episode, post, finish, *, speed, sleep, max_gap)` —
  walks the events in time order, sleeps the real gap between them (scaled by
  `speed`, capped by `max_gap`), posts each, then finishes. Pure: the transport and
  the clock are injected. `run_id(episode)` builds the same identity the console's
  episodeId uses, so a live run and its captured replay line up.
- `bench emit <episode.json> [--hq URL] [--speed N]`: the CLI that binds `post` /
  `finish` to hq over HTTP.

#### Behaviour

- Running `bench emit` against a live hq posts every event of the episode in order,
  paced by its timestamps; a subscriber that attaches mid-run sees the events so far
  then the rest live, ending with the run marked `done`.

#### Acceptance

- `tests/test_emit.py`: time order + single finish, gap scaled by speed and capped,
  zero speed never sleeps, run_id identity. ruff + pytest green.
- Real proof: run the hq binary, `bench emit` a real captured episode at speed 8
  while tailing the SSE stream, and see all its events arrive (captured in the PR).

#### Next

- The console consumes the stream: the live map driven by `EventSource`, with the
  committed snapshot and episodes as the offline fallback.
