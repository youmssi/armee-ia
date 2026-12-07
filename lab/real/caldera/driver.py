"""Drive one Caldera operation from inside the Caldera container (ARM-8b, ADR-010).

The Caldera server has no published port and no outbound access, so the bench cannot
reach its REST API from the host. Instead this script is mounted into the container and
run there (`python3 /caldera-driver/driver.py <adversary_id> <timeout_s>`); it talks to
`localhost:8888`, runs the pinned adversary against the red agents, waits for the
operation to finish and prints the operation report as JSON on stdout. The bench reduces
that report to ground truth with `bench.caldera.reduce_report`.

Stdlib only — it runs under the image's Python, not the project's.
"""

import json
import sys
import time
import urllib.request

BASE = "http://localhost:8888/api/v2"


def _key():
    # The red API key lives in the server's config inside the container.
    for path in ("conf/local.yml", "conf/default.yml"):
        try:
            for line in open(path, encoding="utf-8"):
                if line.strip().startswith("api_key_red:"):
                    return line.split(":", 1)[1].strip()
        except OSError:
            continue
    raise SystemExit("no api_key_red in the Caldera config")


def _call(key, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path, method=method, data=data,
        headers={"KEY": key, "Content-Type": "application/json"},
    )  # fmt: skip
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def run(adversary_id, timeout_s, group="red"):
    key = _key()
    # Beacon fast so a short operation finishes in seconds, not minutes.
    for agent in _call(key, "GET", "/agents"):
        _call(key, "PATCH", "/agents/" + agent["paw"],
              {"sleep_min": 1, "sleep_max": 2, "watchdog": 0})  # fmt: skip
    planner = next(p["id"] for p in _call(key, "GET", "/planners") if p["name"].lower() == "atomic")
    source = next(s["id"] for s in _call(key, "GET", "/sources") if s["name"].lower() == "basic")
    op = _call(key, "POST", "/operations", {
        "name": "armee-" + str(int(time.time())),
        "adversary": {"adversary_id": adversary_id},
        "planner": {"id": planner},
        "source": {"id": source},
        "group": group,
        "auto_close": True,
        "state": "running",
    })  # fmt: skip
    opid = op["id"]
    deadline = time.time() + timeout_s
    state = "running"
    while time.time() < deadline:
        state = _call(key, "GET", "/operations/" + opid)["state"]
        if state in ("finished", "cleanup", "out_of_time"):
            break
        time.sleep(2)
    report = _call(key, "POST", "/operations/%s/report" % opid, {"enable_agent_output": True})
    sys.stderr.write("operation %s final state: %s\n" % (opid, state))
    return report


def count_agents():
    return len(_call(_key(), "GET", "/agents"))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--count":
        print(count_agents())
    else:
        adversary = sys.argv[1]
        timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 180.0
        group = sys.argv[3] if len(sys.argv) > 3 else "red"
        print(json.dumps(run(adversary, timeout, group)))
