### ARM-38 — Speed controls on the replay timeline

**Type:** feature  ·  **Repos:** armee-ia (console)  ·
**Dependencies:** ARM-36 (live map replay)  ·  **Size:** XS

#### Why

The replay played at real time only. A long run — the 177 s real Caldera operation — is tedious at
1×, and a fast scan is over before the eye catches it. Speed controls were on the console's "where it
is going" list.

#### What

`Replay` gains a playback-speed multiplier (0.5× / 1× / 2× / 4×) applied to the per-frame advance;
the chosen speed is a chip row beside the clock. It affects play speed only — scrubbing and the clock
stay in run-time seconds, so the timing read-out is unchanged.

#### Behaviour

- 1× is active by default; clicking 2× or 4× speeds the playback, 0.5× slows it. Works on both the
  per-run page and the home live map (same component).

#### Acceptance

- vitest covers the default-active speed and selecting another. Console typecheck / lint / vitest
  (25) and `next build` green.

#### Next

- Surface the elite's reasoning (ARM-34/37) in the console.
