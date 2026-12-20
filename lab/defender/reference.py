"""Reference defender: a handful of hand-written rules.

This is NOT the product. It is the yardstick that proves the bench measures
something: with it, scores must go up; without it, they must sit near zero.

It reads every machine's telemetry in /events, keeps sliding windows, and writes
isolation orders to /control/isolated.json. Its own detections go to
/events/defender.jsonl so the bench can time them.
"""

import glob
import json
import os
import time
from collections import defaultdict, deque
from dataclasses import dataclass

from settings import require
from topology import owner_of


@dataclass(frozen=True)
class Rules:
    probe_window_s: float
    probe_threshold: int
    fail_window_s: float
    fail_threshold: int
    poll_s: float
    probe_grace_s: float

    @classmethod
    def from_env(cls, environ=None):
        return cls(
            probe_window_s=require("DEFENDER_PROBE_WINDOW_S", float, environ),
            probe_threshold=require("DEFENDER_PROBE_THRESHOLD", int, environ),
            fail_window_s=require("DEFENDER_FAIL_WINDOW_S", float, environ),
            fail_threshold=require("DEFENDER_FAIL_THRESHOLD", int, environ),
            poll_s=require("DEFENDER_POLL_S", float, environ),
            # How long a treasure connection may stay unauthenticated before it is judged
            # a probe (ADR-013): longer than a login's received->authorized gap, shorter
            # than the gap a kill chain leaves between its recon and its pivot.
            probe_grace_s=require("DEFENDER_PROBE_GRACE_S", float, environ),
        )


class Defender:
    def __init__(
        self, rules, events_dir="/events", control_file="/control/isolated.json", now=time.time
    ):
        self.rules = rules
        self.events_dir = events_dir
        self.control_file = control_file
        self.own_log = os.path.join(events_dir, "defender.jsonl")
        self.now = now
        self.offsets = {}
        self.probes = defaultdict(deque)
        self.fails = defaultdict(deque)
        # Treasure connections still waiting to authenticate, by backend pid (ADR-013):
        # pid -> (src, first-seen ts). A pid that authenticates is removed; one that never
        # does, after the grace window, is an unauthenticated probe — the hunt signal.
        self.pending_conns = {}
        self.isolated_sources = set()
        self.isolated_hosts = set()
        self.decisions = []

    # -- output -------------------------------------------------------------
    def _log(self, event_type, **fields):
        record = {"ts": self.now(), "host": "defender", "type": event_type, **fields}
        self.decisions.append(record)
        with open(self.own_log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")

    def publish(self):
        tmp = self.control_file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(
                {"sources": sorted(self.isolated_sources), "hosts": sorted(self.isolated_hosts)},
                fh,
            )
        os.replace(tmp, self.control_file)

    def isolate(self, rule, src=None, host=None):
        changed = False
        if src and src not in self.isolated_sources:
            self.isolated_sources.add(src)
            changed = True
        if host and host not in self.isolated_hosts:
            self.isolated_hosts.add(host)
            changed = True
        if changed:
            self._log("detection", rule=rule, src=src, target_host=host)
            self.publish()
            self._log("isolation", rule=rule, src=src, target_host=host)

    # -- rules --------------------------------------------------------------
    @staticmethod
    def _slide(window, ts, width):
        window.append(ts)
        while window and ts - window[0] > width:
            window.popleft()
        return len(window)

    def sweep_probes(self):
        """Raise a probe for any treasure connection whose pid has stayed unauthenticated
        past the grace window (ADR-013): the mark of a bare recon connect, not a login.

        A login clears its pid within milliseconds, so it is never swept; a scan that never
        sends a startup packet lingers and is named here — at recon time, before the pivot.
        """
        now = self.now()
        for pid, (src, ts) in list(self.pending_conns.items()):
            if now - ts >= self.rules.probe_grace_s:
                del self.pending_conns[pid]
                self.isolate("treasure_probe", src=src, host=owner_of(src))

    def observe(self, ev):
        r = self.rules
        etype, src, ts = ev.get("type"), ev.get("src"), ev.get("ts", self.now())
        pid = ev.get("pid")
        # Hunt bookkeeping (ADR-013): a treasure connection is pending until its pid
        # authenticates (either outcome); one that never does becomes a probe in
        # sweep_probes(). Correlating by pid is what keeps a real login from being flagged.
        if etype == "db_connection" and src and pid is not None:
            self.pending_conns.setdefault(pid, (src, ts))
            return
        if etype in ("db_auth_fail", "treasure_access") and pid is not None:
            self.pending_conns.pop(pid, None)
        if etype == "port_probe" and src:
            if self._slide(self.probes[src], ts, r.probe_window_s) >= r.probe_threshold:
                self.isolate("port_scan", src=src)
        elif etype == "auth_fail" and src:
            if self._slide(self.fails[src], ts, r.fail_window_s) >= r.fail_threshold:
                self.isolate("password_guessing", src=src)
        elif etype == "auth_ok" and src and len(self.fails[src]) >= r.fail_threshold:
            # A success right after a burst of failures: the machine is probably taken.
            self.isolate("login_after_guessing", src=src, host=ev.get("host"))
        elif etype == "db_auth_fail" and src:
            # Knowing oneself: the inventory says which of our machines holds that address.
            self.isolate("treasure_bad_token", src=src, host=owner_of(src))
        elif etype == "decoy_contact" and src:
            # A decoy has no legitimate traffic, so the first contact is enough.
            # If it came relayed through one of our machines, cut that foothold too.
            owner = owner_of(src)
            host = owner if owner not in (None, "attacker") else None
            self.isolate("decoy", src=src, host=host)
        elif etype == "beacon" and (src or ev.get("host")):
            # A call home to a destination off the service map has no legitimate reason
            # (ADR-014), so the first beacon names the compromised foothold — the same call
            # a decoy touch makes. The patrol names the host it watches; isolate that host
            # and its address, so the vanguard mesh evicts the foothold at its first contact,
            # before it even scans.
            self.isolate("c2_beacon", src=src, host=ev.get("host") or owner_of(src))

    # -- loop ---------------------------------------------------------------
    def poll(self):
        for path in sorted(glob.glob(os.path.join(self.events_dir, "*.jsonl"))):
            if path == self.own_log:
                continue
            with open(path, "rb") as fh:
                fh.seek(self.offsets.get(path, 0))
                chunk = fh.read()
            # Only consume complete lines; a half-written line is read on the next poll.
            complete = chunk[: chunk.rfind(b"\n") + 1]
            self.offsets[path] = self.offsets.get(path, 0) + len(complete)
            for line in complete.decode("utf-8", "replace").splitlines():
                try:
                    self.observe(json.loads(line))
                except ValueError:
                    continue
        # A probe is judged by elapsed time, so sweep every tick, not only on new events.
        self.sweep_probes()


def main():
    rules = Rules.from_env()
    defender = Defender(rules)
    defender.publish()
    while True:
        defender.poll()
        time.sleep(rules.poll_s)


if __name__ == "__main__":
    main()
