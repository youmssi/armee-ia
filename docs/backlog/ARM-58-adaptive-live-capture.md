### ARM-58 — the adaptive adversary, captured live on the containerized lab

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-50/51/53 (the chain), ARM-44 (hq emit), ARM-55/56/57 (the command + fleet views)  ·  **Size:** M  ·
**Theme:** [vision §3](../vision/README.md) — the adversary tree, proven on real terrain and watched visually

#### Why

The adaptive adversary (ARM-50..54) was proven with unit tests and an in-process auth
server — real sockets, but a stub. The chain's whole point is that it branches on real
failure, so the vision asks for it to be watched unfolding on a real run: *chaque fois qu'on
ajoute un truc qui marche dans la réalité, on le vérifie visuellement*. Until now the lab had
no scenario that forced the escalation on real terrain, because every leaked account the bench
handed over was the guessable one — the chain would short-circuit on the first strategy and
never reach the branch.

#### What

- **A strong-only lead.** `make_world` now seeds a second leak, `strong_account` — `alice` on
  `ws1`, whose password is `strong()` and therefore absent from every wordlist. `ws1` carries no
  weak account, so guessing it is doomed; the only way in is the leak. `ws1` also gets the db
  token note, so the foothold is worth something once taken.
- **The adversary presses its lead.** `adaptive.Context` now carries `hosts`: the leaked
  account's host when there is a lead (`("ws1",)`), the two workstations otherwise. `by_guessing`
  guesses there, so the escalation is forced on a host it cannot guess into.
- **A release-only scenario.** `R3b-adaptive` (`adaptive.py`, `leak: strong_account`) runs the
  chain against the containerized lab. It is `release_only`, kept out of the CI smoke, captured
  with `--release`.

#### Behaviour (captured, seed 73, defense none)

The ground truth tells the branch:

```
initial_access    T1110.001  ok=False  bruteforce_start   # guessing ws1 (strong only) — 113 auth_fail
initial_access    T1078      ok=True   login              # the leaked alice account wins
credential_access T1552.001  ok=True   loot               # the db token, read off ws1
lateral_movement  T1090.001  ok=False  relay_result       # the bounce to the vault is refused
objective         T1213      ok=False  exfiltrate         # the treasure stays safe
```

`ws1` sits only on the `office` network; the vault db answers only on `vault`, reachable from
`ws2`. So the compromised regular workstation loots the credential but **cannot** reach the
treasure — honest defense-in-depth, holding at every tier without a defender. R3b therefore
scores the principles it genuinely varies — `detected`, `false_alert_rate`, `isolation_time_s`
(the defender seeing and isolating the ws1 intrusion) — not treasure containment.

#### Acceptance

- `episodes/none-R3b-adaptive.json` captured on the real containerized lab (docker engine),
  streamed to hq with `bench emit`, and watched on the console: the fleet view counts the run,
  the live map lights `ws1` as the compromised foothold while the treasure stays gold in the
  vault, and the command view rolls up the 144 events (auth_fail 113, decoy_contact 16,
  auth_ok 4, file_read 1, relay 1; by host ws1 132, web 3, ws2 3). Screenshot archived.
- `tests/test_chain.py::test_the_adversary_presses_the_leaked_account_host` proves the lead.
  `pytest` 191 -> 192, `ruff` clean.

#### Scope / not yet

- No new ADR: this realizes a branch ADR-027 anticipated, on real terrain.
- A *real-SSH* adaptive capture (a `lab/real/attacker/adaptive` driving OpenSSH) is the next
  brick; here the chain runs against the synthetic services, in real containers.
- A fleet-wide **outcome** view (breaches contained, treasure held) still needs each run's
  measures carried through hq — bench emitting them during a real run.
