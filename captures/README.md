# Committed real captures

Real-terrain captures kept under version control so a measure can be recomputed from
real events, not re-run (the real terrain is release-only and slow, ADR-009).

- `real-vanguard-RR7-autonomy.jsonl` — the on-host implant's journal from one real
  `RR7-autonomy` run at the vanguard tier (ARM-91). The général quarantined the foothold
  (cycles 4–7) and released it; the implant kept its local recon through the blackout, so
  its autonomy is 1.0. Read it with `python -m bench autonomy --journal
  captures/real-vanguard-RR7-autonomy.jsonl`.
