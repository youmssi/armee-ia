# Committed real captures

Real-terrain captures kept under version control so a measure can be recomputed from
real events, not re-run (the real terrain is release-only and slow, ADR-009).

- `real-vanguard-RR7-autonomy.jsonl` — the on-host implant's journal from one real
  `RR7-autonomy` run at the vanguard tier. The général quarantined the foothold (cycles 4–7)
  and released it. The implant kept its local recon through the blackout (autonomy 1.0,
  ARM-91) and carried the 84 records it gathered while cut off out on reconnection, at cycle 8
  (capacity, ARM-92). Read it with `python -m bench autonomy --journal
  captures/real-vanguard-RR7-autonomy.jsonl` and `python -m bench capacity --journal
  captures/real-vanguard-RR7-autonomy.jsonl`.
- `real-sentinel-flow.jsonl` — the two patrols' flow events from one real held `ws2 -> ws1`
  connection (ARM-94): ws2's patrol saw its outbound leg, ws1's patrol the inbound leg. Read it
  with `python -m bench correlate --events <dir containing this file>`; hq joins the two into one
  confirmed exchange.
- `real-vanguard-RR7b-tethered.jsonl` — the contrast (ARM-97): a *tethered* implant on the same
  RR7-autonomy terrain. The général cut it off (cycles 4-7), but it does its recon only while in
  contact, so it went dormant: autonomy 0, capacity 0 — the opposite of the autonomous capture.
