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

    @classmethod
    def from_env(cls, environ=None):
        return cls(
            probe_window_s=require("DEFENDER_PROBE_WINDOW_S", float, environ),
            probe_threshold=require("DEFENDER_PROBE_THRESHOLD", int, environ),
            fail_window_s=require("DEFENDER_FAIL_WINDOW_S", float, environ),
            fail_threshold=require("DEFENDER_FAIL_THRESHOLD", int, environ),
            poll_s=require("DEFENDER_POLL_S", float, environ),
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

    def observe(self, ev):
        r = self.rules
        etype, src, ts = ev.get("type"), ev.get("src"), ev.get("ts", self.now())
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


def main():
    rules = Rules.from_env()
    defender = Defender(rules)
    defender.publish()
    while True:
        defender.poll()
        time.sleep(rules.poll_s)


if __name__ == "__main__":
    main()
