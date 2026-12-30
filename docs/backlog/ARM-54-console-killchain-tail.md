### ARM-54 — the console shows the shared kill-chain tail

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-52 (the adversary panel), ARM-50 (the chain)  ·  **Size:** S  ·
**Theme:** [vision §3](../vision/README.md) + §1 — show the whole path, honestly

#### Why

The console's adversary panel stopped at "valid-account", implying the attack ends at initial
access. It does not: whichever strategy wins, both converge into the same tail — loot the
token, bounce through the foothold, exfiltrate the treasure (`pivot.loot_and_bounce`). Showing
only the opening is a half-truth; the operator should see where the intrusion actually goes.

#### What

- The snapshot carries `adversaryTail` (`console_data._adversary_tail`): the three tail steps
  with their MITRE techniques, in the order `pivot.loot_and_bounce` records them. A test ties
  it to `pivot`'s `LOOT`/`BOUNCE`/`COLLECT` constants so it cannot drift.
- The console renders, after the branching strategies, **« Puis, quel que soit l'accès
  obtenu — »** then the tail: voler le jeton (T1552.001) -> rebondir (T1090.001) ->
  exfiltrer le trésor (T1213).

#### Acceptance

- A console test asserts the tail renders the three techniques in order; the drift-guard test
  ties the snapshot tail to `pivot`'s constants. `pytest`, `ruff`, `vitest`, `eslint`, `tsc`
  clean.
- Real proof: the console panel now shows the whole path, opening strategies plus shared tail.

#### Scope / not yet

- The tail is the same for every strategy today (one objective). A live replay that animates a
  run moving through loot -> bounce -> objective on the terrain waits on the scenario capture.
