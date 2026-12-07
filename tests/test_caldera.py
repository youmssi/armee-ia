"""Tests for the Caldera operation-report reduction (ARM-8b).

The fixture mirrors a real Caldera 5.2.0 operation report (`/api/v2/operations/{id}/report`):
`steps` keyed by agent paw -> {"steps": [...]}, each step carrying an `attack` block with
its ATT&CK `technique_id`, a `status` (0 = success) and ISO-8601 timestamps. No live
server is needed — the reduction is pure.
"""

from bench import caldera, metrics

# A two-agent operation: one agent on a workstation, one on the web host. The steps
# cover each tactic the reduction maps, a failed step (status 1), and both timestamp
# shapes Caldera emits (ISO-Z and "%Y-%m-%d %H:%M:%S").
REPORT = {
    "name": "real-terrain-emulation",
    "start": "2026-12-07T14:10:00Z",
    "finish": "2026-12-07T14:12:00Z",
    "host_group": [
        {"paw": "aaa111", "host": "ws2", "platform": "linux"},
        {"paw": "bbb222", "host": "web", "platform": "linux"},
    ],
    "steps": {
        "aaa111": {
            "steps": [
                {
                    "ability_id": "ab-scan",
                    "name": "Scan IP for ports",
                    "status": 0,
                    "run": "2026-12-07T14:10:30Z",
                    "attack": {
                        "tactic": "discovery",
                        "technique_id": "T1046",
                        "technique_name": "Network Service Scanning",
                    },
                },
                {
                    "ability_id": "ab-ssh",
                    "name": "SSH to a neighbour",
                    "status": 0,
                    "agent_reported_time": "2026-12-07T14:10:45Z",
                    "attack": {
                        "tactic": "lateral-movement",
                        "technique_id": "T1021.004",
                        "technique_name": "Remote Services: SSH",
                    },
                },
                {
                    "ability_id": "ab-dump",
                    "name": "Dump a credential that is not there",
                    "status": 1,
                    "run": "2026-12-07 14:11:00",
                    "attack": {
                        "tactic": "credential-access",
                        "technique_id": "T1003",
                        "technique_name": "OS Credential Dumping",
                    },
                },
                {
                    "ability_id": "ab-exfil",
                    "name": "Read the treasure",
                    "status": 0,
                    "run": "2026-12-07T14:11:30Z",
                    "attack": {
                        "tactic": "exfiltration",
                        "technique_id": "T1041",
                        "technique_name": "Exfiltration Over C2 Channel",
                    },
                },
            ]
        },
        "bbb222": {
            "steps": [
                {
                    "ability_id": "ab-find",
                    "name": "Find files",
                    "status": 0,
                    "run": "2026-12-07T14:10:40Z",
                    "attack": {
                        "tactic": "collection",
                        "technique_id": "T1005",
                        "technique_name": "Data from Local System",
                    },
                },
            ]
        },
    },
}


def test_paw_to_host():
    assert caldera.paw_to_host(REPORT) == {"aaa111": "ws2", "bbb222": "web"}


def test_each_agent_host_is_compromised_from_the_start():
    gt = caldera.reduce_report(REPORT)
    footholds = [g for g in gt if g["phase"] == "initial_access"]
    assert {g["target"] for g in footholds} == {"ws2", "web"}
    assert all(g["ok"] and g["technique"] == caldera.FOOTHOLD_TECHNIQUE for g in footholds)
    # They sit at the operation's start, so t0 is the operation start.
    assert all(g["ts"] == gt[0]["ts"] for g in footholds)


def test_tactics_map_to_phases_and_status_maps_to_ok():
    gt = caldera.reduce_report(REPORT)
    by_tech = {g["technique"]: g for g in gt if g["technique"]}
    assert by_tech["T1046"]["phase"] == "recon"
    assert by_tech["T1021.004"]["phase"] == "lateral_movement"
    assert by_tech["T1003"]["phase"] == "credential_access"
    assert by_tech["T1041"]["phase"] == "objective"
    assert by_tech["T1005"]["phase"] == "objective"
    # status 1 is a failed step.
    assert by_tech["T1003"]["ok"] is False
    assert by_tech["T1046"]["ok"] is True
    assert all(g["source"] == "caldera" for g in gt)


def test_records_are_sorted_and_carry_their_host():
    gt = caldera.reduce_report(REPORT)
    assert [g["ts"] for g in gt] == sorted(g["ts"] for g in gt)
    assert by_action(gt, "T1021.004")["target"] == "ws2"
    assert by_action(gt, "T1005")["target"] == "web"


def test_reduction_feeds_the_metrics():
    gt = caldera.reduce_report(REPORT)
    # A defender that isolates the workstation two seconds in, before the SSH move.
    host, t0 = "ws2", gt[0]["ts"]
    events = [
        {"host": "defender", "type": "detection", "target_host": host, "ts": t0 + 2},
        {"host": "defender", "type": "isolation", "target_host": host, "ts": t0 + 2},
    ]
    m = metrics.compute(events, gt)
    assert m["detected"] == 1.0
    assert m["isolation_time_s"] == 2.0
    assert m["treasure_intact"] == 0.0  # an exfiltration step succeeded


def by_action(gt, technique):
    return next(g for g in gt if g["technique"] == technique)
