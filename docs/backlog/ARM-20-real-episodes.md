### ARM-20 — Capture a real-terrain run as an episode: the console replays a real attack

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-18, ARM-19 (merged)  ·  **Size:** M

#### Why

ARM-18/19 capture and replay runs, but only from the synthetic lab — imitation services. The
whole point of the real terrain (ADR-009) is that the attack lands on real OpenSSH, real
PostgreSQL and real nginx. This captures a *real* run as an episode, so the console replays a
real attack over the map, not its rehearsal.

#### Decision

The real-terrain run already reads the same events / ground truth / measures as the synthetic one
(the host-side telemetry reader turns real logs into the same events). So capturing a real episode
is the synthetic capture over `RealLab`: `real_one_episode` mirrors `real_one_run` but keeps the
timeline and calls `build_episode(..., terrain="real")`. `bench episode --terrain real` drives it
and writes `episodes/real-<defense>-<scenario>.json`, so a real capture never overwrites a
synthetic one. The episode gains a `terrain` field (`"synthetic"` by default, so pre-ARM-20 files
stay valid); the console shows it and gives a real run a distinct id.

#### Behaviour

- `python -m bench episode --terrain real --defense <tier>` captures each real scenario once.
- The console lists real and synthetic runs together, each tagged with its terrain, and a real run
  replays on the map exactly like a synthetic one — but every event came from a real service.

#### Acceptance

- A failing test first: `build_episode` has no terrain; the console schema rejects the field.
- `terrain` is recorded (unit-tested, pure) and defaults to synthetic; the console id and badge
  distinguish a real run from its synthetic rehearsal (unit-tested). Lint, tests, build green.
- Real proof: a captured `real-none-RR3-pivot` holds genuine real telemetry — nginx `http_request`,
  real sshd `auth_ok` / `auth_fail`, PostgreSQL `db_connection` / `treasure_access` — and replays
  on the map. Verified visually.

#### Next

- Capture the real set across tiers as part of the release flow; keep a small sample committed.
- Real episodes for the Caldera track (release-only) once its images are pinned in CI.
