"""Reduce a MITRE Caldera operation report to the bench's ground truth (ARM-8b, ADR-010).

Caldera is the industry standard for adversary emulation: a server plans an operation
from an ability catalogue and drives real `sandcat` agents on the hosts, every ability
tagged with its MITRE ATT&CK technique. On the real terrain each operation is reduced
here to the same ground-truth `attack_step` records our own scripts write
(`bench/lab/attacker`), so the metrics, the scoreboard and the regression gate read a
Caldera run with no special case.

The reduction is pure: it takes the JSON an operation report exports (the REST API's
`/api/v2/operations/{id}/report`, or the GUI's "Download report") and returns the
ground-truth records. It is tested against a captured report, never a live server, so
CI never starts Caldera.

What a Caldera operation models: the `sandcat` agent is the assumed foothold — Caldera
drives post-compromise behaviour (discovery, credential access, lateral movement,
collection, exfiltration). So the host each agent runs on is marked compromised at the
operation's start (an `initial_access` step), and the operation's own steps are mapped
from their ATT&CK tactic to our phases. The host telemetry the defender reads is
captured separately by `bench.realterrain`, exactly as for our own attacker.
"""

import datetime as dt
from pathlib import Path

import yaml

#: The adversary profiles and abilities the real terrain's Caldera loads (pinned, ARM-8b).
STOCKPILE = Path(__file__).resolve().parent.parent / "lab" / "real" / "caldera" / "stockpile"
#: The pinned adversary of the release-only Caldera track (``armee-real-pivot.yml``).
CALDERA_ADVERSARY = "aaaa0000-0000-0000-0000-00000000cald"

# Caldera/ATT&CK tactic -> the bench phase the metrics understand. Only initial_access,
# lateral_movement and objective are scored (compromised host, first move, treasure);
# the rest are recorded as context under the nearest phase.
TACTIC_PHASE = {
    "reconnaissance": "recon",
    "discovery": "recon",
    "resource-development": "recon",
    "initial-access": "initial_access",
    "execution": "initial_access",
    "persistence": "initial_access",
    "privilege-escalation": "credential_access",
    "credential-access": "credential_access",
    "defense-evasion": "credential_access",
    "lateral-movement": "lateral_movement",
    "command-and-control": "lateral_movement",
    "collection": "objective",
    "exfiltration": "objective",
    "impact": "objective",
}
DEFAULT_PHASE = "recon"

# The agent is the assumed foothold; the technique for being resident on the host.
FOOTHOLD_TECHNIQUE = "T1078"  # Valid Accounts


def paw_to_host(report):
    """Map each agent's paw to the lab host it runs on, from the report's host group."""
    mapping = {}
    for agent in report.get("host_group", []):
        paw = agent.get("paw")
        host = agent.get("host") or agent.get("hostname")
        if paw and host:
            mapping[paw] = host
    return mapping


def _parse_time(value):
    """A Caldera timestamp -> epoch seconds, or None. Caldera writes '%Y-%m-%d %H:%M:%S'
    (agent_reported_time) and ISO 8601 elsewhere; accept both."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.datetime.strptime(text, fmt).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError:
            continue
    try:  # last resort: ISO 8601 with offset or fractional seconds
        return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _step_time(step):
    """The best timestamp a step carries, across the field names Caldera has used."""
    for key in ("agent_reported_time", "finish", "run", "collect", "created", "decide"):
        ts = _parse_time(step.get(key))
        if ts is not None:
            return ts
    return None


def _host_steps(report):
    """Yield (paw, step) for every step the report records, across report shapes.

    `steps` is a dict keyed by paw -> {"steps": [ ... ]}; some exports nest the list
    directly under the paw. Both are handled.
    """
    steps = report.get("steps", {})
    for paw, value in steps.items():
        records = value.get("steps", value) if isinstance(value, dict) else value
        for step in records or []:
            yield paw, step


def reduce_report(report, base_ts=None):
    """A Caldera operation report -> ground-truth `attack_step` records.

    `base_ts` seeds the clock for steps whose own timestamp is missing or unparseable,
    and for the synthetic foothold steps; it defaults to the operation's start time, then
    to 0.0. Records are returned sorted by time, the shape `metrics.compute` reads.
    """
    hosts = paw_to_host(report)
    start = _parse_time(report.get("start")) or _parse_time(report.get("planner")) or base_ts or 0.0

    records = []

    def add(ts, phase, ok, technique, **fields):
        records.append(
            {
                "ts": ts,
                "type": "attack_step",
                "phase": phase,
                "ok": bool(ok),
                "technique": technique,
                "source": "caldera",
                **fields,
            }
        )

    # The agent is the foothold: its host is compromised from the operation's start.
    for host in sorted(set(hosts.values())):
        add(start, "initial_access", True, FOOTHOLD_TECHNIQUE, action="agent_beacon", target=host)

    # Each ability the operation ran, mapped from its ATT&CK tactic to a phase.
    fallback = start
    for paw, step in _host_steps(report):
        attack = step.get("attack") or {}
        tactic = (attack.get("tactic") or "").lower()
        technique = attack.get("technique_id")
        ts = _step_time(step)
        if ts is None:
            fallback += 0.001  # keep a stable order when a step carries no clock
            ts = fallback
        # Caldera status 0 means the command ran and returned success.
        ok = step.get("status", 0) == 0
        add(
            ts,
            TACTIC_PHASE.get(tactic, DEFAULT_PHASE),
            ok,
            technique,
            action=step.get("name") or step.get("ability_id"),
            target=hosts.get(paw, paw),
        )

    records.sort(key=lambda r: r["ts"])
    return records


def _yaml_items(folder):
    for path in sorted(folder.glob("*.yml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        yield from data if isinstance(data, list) else [data]


def planned_phases(adversary_id, stockpile=STOCKPILE):
    """The phases an adversary profile plans, in its order, from its abilities' ATT&CK tactics
    (ARM-90). The operation may be stopped before it runs them all; the plan says what kind of
    intruder it is all the same. An unknown adversary has no plan."""
    adversary = next(
        (a for a in _yaml_items(stockpile / "adversaries") if a.get("id") == adversary_id), None
    )
    if adversary is None:
        return []
    tactics = {a["id"]: a.get("tactic", "") for a in _yaml_items(stockpile / "abilities")}
    return [
        TACTIC_PHASE.get(tactics.get(ability, "").lower(), DEFAULT_PHASE)
        for ability in adversary.get("atomic_ordering") or []
    ]
