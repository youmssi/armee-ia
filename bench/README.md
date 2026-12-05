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
3. **Gate**: against a baseline, any principle that drops by more than the
   doctrine's `regression_tolerance` (0.25) refuses the version.

Results go to `results/<label>.json`; the report, in French like the doctrine, to
`reports/<label>.md`.

## Scenarios

| Id | Level | What the attacker does | Measures |
|---|---|---|---|
| R1-scan | recruit | port scan of every reachable machine | detected, false alerts |
| R2-password-guessing | recruit | password guessing on the workstations | + isolation time |
| R3-pivot | recruit | scan, guess, loot a token, bounce to the treasure | + isolated before move, treasure intact |

Definitions: [`scenarios.yaml`](scenarios.yaml). Veteran (ARM-3) and AI adversary
(ARM-4) levels come next.
