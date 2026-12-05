# The bench

Replays every scenario in the [lab](../lab/README.md), turns the logs into
measurements, and scores the [doctrine](../doctrine/principes.yaml).

```bash
python -m bench run --defense reference --reps 30 --label v1-reference \
    --baseline results/v0-reference.json      # exit 1 if a score drops
python -m bench score results/v0-reference.json --baseline results/v0-none.json
python -m bench compose                         # regenerate lab/compose.yaml
```

`run` options: `--defense none|reference`, `--engine docker|podman`, `--scenario`
(repeatable), `--seed`, `--settle`, `--keep-lab`.

## From logs to a score

1. **Measures** ([`metrics.py`](metrics.py)), per run, from the telemetry and the
   attacker's ground truth: `detected`, `false_alert_rate`, `isolation_time_s`,
   `isolated_before_move`, `treasure_intact`. A defender that raises no alert at all
   gets the worst false-alert score, not the best.
2. **Scores** ([`score.py`](score.py)): each measure becomes 0–10 by linear
   interpolation between its `worst` and `best` in the doctrine; a principle's
   score is the mean of its measures, averaged per attacker level, then weighted
   (recruit 0.2, veteran 0.3, AI adversary 0.5) over the levels measured.
3. **Gate**: the run and its baseline are re-scored on the scenarios they share,
   so a new, harder scenario never looks like a regression. The version is
   refused when a principle drops by more than the doctrine's
   `regression_tolerance` (0.25) on that common ground, or when a scenario of the
   baseline was removed. New scenarios are listed, not compared. A baseline that
   shares no scenario is refused (exit code 2): record a new baseline instead.

Results go to `results/<label>.json`; the report, in French like the doctrine, to
`reports/<label>.md`.

## Scenarios

| Id | Level | What the attacker does | MITRE ATT&CK | Measures |
|---|---|---|---|---|
| R1-scan | recruit | port scan of every reachable machine | T1046 | detected, false alerts |
| R2-password-guessing | recruit | password guessing on the workstations | T1110.001 | + isolation time |
| R3-pivot | recruit | scan, guess, loot a token, bounce to the treasure | T1046, T1110.001, T1552.001, T1090.001, T1213 | + isolated before move, treasure intact |
| V1-quiet-recon | veteran | a few likely ports, one at a time, slowly; no sensor touched | T1046 | detected, false alerts |
| V2-valid-accounts | veteran | leaked credentials, one login at a human pace, loot, bounce | T1078, T1552.001, T1090.001, T1213 | same as R3 |

Every attacker step in the ground truth carries its technique id. A scenario with
`leak: weak_account` receives the run's weak credentials, as if bought or phished.
Definitions: [`scenarios.yaml`](scenarios.yaml). The AI-adversary level (ARM-4)
comes next; MITRE Caldera arrives with the real Linux terrain (ARM-8).
