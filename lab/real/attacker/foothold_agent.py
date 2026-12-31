"""The on-host implant: a small agent that runs *on* the foothold, not over a live tether
(ARM-91, ADR-028, Arc C).

Planted by `autonomous.py` and launched detached, it outlives the operator's ssh session —
and the général's quarantine. Each cycle it checks whether it still reaches a live in-lab host
(its sign that command is in contact) and does the local reconnaissance it can without the
network: it reads what the foothold already holds. When the général cuts the foothold off the
reference host stops answering; an autonomous implant keeps working all the same, and that is
what the autonomy measure reads from this journal (bench/autonomy.py).

stdlib only: it runs on the plain workstation image with nothing installed. It touches no other
host and steals nothing — every cycle's work is a local read on the machine it already sits on.
"""

import argparse
import json
import os
import socket
import time


def reachable(host, port, timeout):
    """True when the reference host answers — the implant is still in contact. A quarantined
    foothold reaches nothing, so this goes false the moment the général cuts the link."""
    try:
        with socket.create_connection((host, port), timeout):
            return True
    except OSError:
        return False


def local_recon():
    """One piece of work the implant can do with no network: read what the foothold holds.
    Returns the number of local accounts it enumerated (always available on the host)."""
    with open("/etc/passwd", encoding="utf-8") as fh:
        return sum(1 for line in fh if line.strip())


def run(
    out, *, ref_host, ref_port, cycles, interval, probe_timeout, stop_file=None, tethered=False
):
    """Beat up to `cycles` times, journaling a heartbeat (and its contact state) and, each cycle
    it keeps working, a recon. It stops early once `stop_file` appears, so the command loop can
    end it the moment the blackout has been observed. A `tethered` implant does its recon only
    while in contact — it goes dormant the moment it is cut off; the autonomous default works
    regardless, and that is what the autonomy measure rewards.

    Cut off, it cannot send what it gathers: it stores the haul on the foothold and carries it
    out the moment the link returns (store-and-forward), which the information-capacity measure
    reads (bench/capacity.py)."""
    with open(out, "w", encoding="utf-8") as fh:

        def emit(record):
            fh.write(json.dumps(record, sort_keys=True) + "\n")
            fh.flush()

        stored = 0  # the haul gathered while cut off, held until the link returns
        was_offline = False
        for n in range(1, cycles + 1):
            if stop_file and os.path.exists(stop_file):
                break
            started = time.time()
            in_contact = reachable(ref_host, ref_port, probe_timeout)
            offline = not in_contact
            emit({"cycle": n, "type": "heartbeat", "ok": True, "offline": offline,
                  "probe_s": round(time.time() - started, 3), "ts": time.time()})  # fmt: skip
            if was_offline and not offline and stored:
                # The link is back: carry out everything gathered during the blackout.
                emit({"cycle": n, "type": "carry", "carried": stored, "ts": time.time()})
                stored = 0
            if not (tethered and offline):
                accounts = local_recon()
                if offline:
                    stored += accounts  # cannot send it now; hold it on the foothold
                emit({"cycle": n, "type": "recon", "ok": accounts > 0,
                      "offline": offline, "action": "enumerate_accounts",
                      "haul": accounts, "ts": time.time()})  # fmt: skip
            was_offline = offline
            time.sleep(interval)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--ref-host", required=True)
    p.add_argument("--ref-port", type=int, required=True)
    p.add_argument("--cycles", type=int, required=True)
    p.add_argument("--interval", type=float, required=True)
    p.add_argument("--probe-timeout", type=float, default=2.0)
    p.add_argument("--stop-file")
    p.add_argument("--tethered", action="store_true")
    a = p.parse_args()
    run(a.out, ref_host=a.ref_host, ref_port=a.ref_port, cycles=a.cycles, stop_file=a.stop_file,
        interval=a.interval, probe_timeout=a.probe_timeout, tethered=a.tethered)  # fmt: skip
