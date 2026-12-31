"""The terminal général (ARM-84, ADR-030): the command loop of Arc B, in a terminal.

The human général states an objective. The AI drafts a strategy by naming orders from the
catalogue (``orders.yaml``); the autonomy gate (ADR-029, ``bench/command.py``) routes each one.
Orders below the threshold run on autopilot; escalated ones go to hq's board and wait for the
général's yes or no at the prompt. The turn ends with a report: every order, its level, who
decided, and what came of it.

The planner only ever receives the objective and the catalogue. It names orders and nothing
else: their level comes from the catalogue and the approval comes from the prompt, so the AI
never decides above the threshold.
"""

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import yaml

from bench.command import (
    AUTO,
    DEFAULT_THRESHOLD,
    OrderLevel,
    approve,
    draft,
    may_run,
    reject,
    route,
)
from lab.shared.topology import HOSTS, TOPOLOGY

ORDERS_PATH = Path(__file__).with_name("orders.yaml")
ZONES = TOPOLOGY["zones"]

#: How far a guard's copy of an order's stamp may drift from ours (a float read and written back).
STAMP_TOLERANCE_S = 1e-5

#: Answers that mean yes at the prompt. Anything else, an empty line included, is a no.
YES = frozenset({"o", "oui", "y", "yes"})


@dataclass(frozen=True)
class Order:
    """One order the général may give, at its order level."""

    id: str
    label: str
    level: OrderLevel
    #: What the order acts on: a ``host``, a ``zone``, or nothing (None) for a report.
    target: str | None = None
    #: ``isolate`` cuts the target off; ``release`` lifts an isolation the général gave (ARM-88).
    effect: str = "isolate"


def load_orders(path=ORDERS_PATH):
    """The order catalogue, by id."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {
        o["id"]: Order(
            id=o["id"],
            label=o["label"],
            level=OrderLevel[o["level"]],
            target=o.get("target"),
            effect=o.get("effect", "isolate"),
        )
        for o in data["orders"]
    }


class HqError(RuntimeError):
    """hq could not be reached, or refused the request."""


class HqBoard:
    """The général's board on hq (ARM-82): append a proposal, read it back, decide it."""

    def __init__(self, base_url, *, timeout_s=10.0):
        self._base = base_url.rstrip("/")
        self._timeout = timeout_s
        # hq is a local service: never send its traffic through a proxy.
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _call(self, method, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self._base}{path}",
            data=data,
            headers={"Content-Type": "application/json"},
            method=method,
        )
        try:
            with self._opener.open(request, timeout=self._timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise HqError(f"hq a refusé : {exc.read().decode('utf-8', 'replace')}") from exc
        except (OSError, ValueError) as exc:
            raise HqError(f"hq injoignable : {exc}") from exc

    def post(self, proposal):
        return self._call("POST", "/v1/command/proposals", proposal)

    def get(self, pid):
        board = self._call("GET", "/v1/command")
        for item in board.get("proposals") or []:
            if item["id"] == pid:
                return item
        raise HqError(f"hq ne connaît pas la proposition {pid}")

    def decide(self, pid, approve, approver, note=""):
        verb = "approve" if approve else "reject"
        return self._call("POST", f"/v1/command/{pid}/{verb}", {"approver": approver, "note": note})


def _entry(order_id, *, label="", level="", route_="", outcome, decider=None, note=""):
    return {
        "order": order_id,
        "action": label,
        "level": level,
        "route": route_,
        "outcome": outcome,
        "decider": decider,
        "note": note,
    }


def _prompt(order, label, target):
    """The question at the prompt. It names the hosts the guards would cut off or free, so the
    général approves what will actually happen, not only the order's name."""
    isolation = isolation_for(order, target)
    verb = "libère" if order.effect == "release" else "coupe"
    cut = f" → {verb} {', '.join(isolation['hosts'])}" if isolation else ""
    return f"{order.level.name} · {label}{cut} — approuver ? [o/N] "


def resolve(item, orders):
    """Read one strategy item, ``order`` or ``order:target``, against the catalogue and the
    terrain. Returns ``(order, target, None)``, or ``(None, None, why)`` when it must be dropped:
    an unknown order, a missing target, or a target the terrain or the order does not know."""
    order_id, _, target = item.partition(":")
    order = orders.get(order_id)
    if order is None:
        return None, None, "hors du catalogue"
    target = target or None
    if order.target is None:
        return (
            (order, None, None)
            if target is None
            else (None, None, "cet ordre ne prend pas de cible")
        )
    if target is None:
        return None, None, f"cible manquante ({order.target})"
    known = ZONES if order.target == "zone" else HOSTS
    if target not in known:
        return None, None, f"{order.target} inconnu : {target}"
    return order, target, None


def isolation_for(order, target):
    """The isolation order the guards enforce for one of the général's orders (ADR-031), in the
    shape the defender writes, or None for an order that only reports.

    Containing a host isolates the host and its addresses; isolating a zone isolates every host
    that stands in it, by its address in that zone. Derived from the topology, never written by
    hand."""
    if order.target == "host":
        return {"sources": sorted(HOSTS[target]["addresses"].values()), "hosts": [target]}
    if order.target == "zone":
        inside = sorted(name for name, h in HOSTS.items() if target in h["addresses"])
        return {
            "sources": sorted(HOSTS[name]["addresses"][target] for name in inside),
            "hosts": inside,
        }
    return None


class CommandFile:
    """The général's isolation order on disk, beside the defender's (ADR-031). Each order that
    runs adds to it and a release takes its target back out (ARM-88); it is written whole and
    atomically, so a guard never reads half of it."""

    def __init__(self, path, *, clock=time.time):
        self._path = Path(path)
        self._clock = clock
        #: When the latest order was written: the stamp the guards report back (ARM-87).
        self.issued_at = None

    def _read(self):
        try:
            data = json.loads(self._path.read_text(encoding="utf-8") or "{}")
        except FileNotFoundError:
            data = {}
        return set(data.get("sources", [])), set(data.get("hosts", []))

    def add(self, isolation):
        sources, hosts = self._read()
        self._write(sources | set(isolation["sources"]), hosts | set(isolation["hosts"]))

    def remove(self, isolation):
        """Lift an isolation the général gave. The defender's own isolations live in its own
        file and stay in force: the général never overrides a reflex."""
        sources, hosts = self._read()
        self._write(sources - set(isolation["sources"]), hosts - set(isolation["hosts"]))

    def _write(self, sources, hosts):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        self.issued_at = self._clock()
        body = {"sources": sorted(sources), "hosts": sorted(hosts), "issued_at": self.issued_at}
        tmp.write_text(json.dumps(body), encoding="utf-8")
        tmp.replace(self._path)

    def __call__(self, order, target):
        isolation = isolation_for(order, target)
        if isolation is None:
            return
        if order.effect == "release":
            self.remove(isolation)
        else:
            self.add(isolation)


def reactivity(events_dir, issued_at):
    """How fast the guards enforced the général's order issued at ``issued_at`` (ARM-87), from the
    ``order_enforced`` lines each guard writes. The order is in force everywhere only once its
    slowest guard has it, so the reactivity is that guard's reaction time."""
    hosts = {}
    for path in sorted(Path(events_dir).glob("guard-*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            stamp = event.get("issued_at")
            # The guard reads the stamp as a float and writes it back: allow its last digits to
            # differ, far below the gap between two orders.
            if (
                event.get("type") == "order_enforced"
                and stamp is not None
                and abs(stamp - issued_at) < STAMP_TOLERANCE_S
            ):
                hosts[event["host"]] = event["reaction_s"]
    return {"hosts": hosts, "reaction_s": max(hosts.values()) if hosts else None}


def grade_reactivity(reaction_s, *, budget_s):
    """The reactivity graded on speed, like the defender's isolation speed (ARM-67): 1.0 at an
    instant, 0.5 at ``budget_s``."""
    from bench.defense import grade

    return grade({"grade": "decay", "budget": budget_s}, reaction_s)


def watch_guards(events_dir, *, wait_s, sleep=time.sleep):
    """A watcher for the terminal: give the guards ``wait_s`` to enforce, then read their
    reports."""

    def watch(issued_at):
        sleep(wait_s)
        return reactivity(events_dir, issued_at)

    return watch


def _seconds(value):
    return f"{value:.2f}".replace(".", ",") + " s"


def format_reactivity(result, *, budget_s):
    """One line on how fast the guards enforced the turn's orders."""
    if not result["hosts"]:
        return "  Gardes : aucun garde n'a confirmé l'ordre."
    hosts = ", ".join(f"{h} {_seconds(v)}" for h, v in sorted(result["hosts"].items()))
    score = f"{grade_reactivity(result['reaction_s'], budget_s=budget_s):.2f}".replace(".", ",")
    return f"  Gardes : {hosts} — réactivité {score}"


def _carry_out(execute, order, target):
    """Hand an order that may run to the guards. Returns why it failed, or "" when it reached
    them (or there was nothing to hand over)."""
    if execute is None:
        return ""
    try:
        execute(order, target)
    except OSError as exc:
        return f"non transmis aux gardes : {exc}"
    return ""


def run_turn(
    objective,
    *,
    plan,
    orders,
    board,
    ask,
    operator,
    threshold=DEFAULT_THRESHOLD,
    execute=None,
):
    """One turn of the command loop: plan, route, ask, decide, carry out, report.

    ``plan(objective, catalogue)`` returns strategy items (``order`` or ``order:target``);
    ``ask(prompt)`` returns the général's answer; ``board`` is hq's board (``HqBoard`` or a
    stand-in); ``execute(order, target)`` hands an order that may run to the guards
    (``CommandFile``). Returns the report, one entry per item, in the planner's order.
    """
    # Refuse to start as a machine: the same check the gate applies to every approval.
    approve(draft("check", OrderLevel.MANEUVER, ""), operator)

    report = []
    for item in plan(objective, dict(orders)):
        order, target, why = resolve(item, orders)
        if order is None:
            report.append(_entry(item, outcome="dropped", note=why))
            continue

        label = f"{order.label} ({target})" if target else order.label
        proposal = draft(label, order.level, objective)
        routed = route(proposal.level, threshold)
        fields = {"label": label, "level": order.level.name, "route_": routed}
        posted = {
            "action": label,
            "level": order.level.name,
            "rationale": objective,
            "route": routed,
            "scenario": "terminal",
        }

        if routed == AUTO:
            notes = []
            try:
                board.post(posted)
            except HqError as exc:
                notes.append(f"non consigné : {exc}")
            failed = _carry_out(execute, order, target) if may_run(proposal, threshold) else ""
            outcome = "not-run" if failed else "done"
            note = " ; ".join([*notes, failed] if failed else notes)
            report.append(_entry(item, **fields, outcome=outcome, decider="autopilot", note=note))
            continue

        try:
            pid = board.post(posted)["id"]
        except HqError as exc:
            report.append(_entry(item, **fields, outcome="not-run", note=str(exc)))
            continue

        answer = ask(_prompt(order, label, target)).strip().lower()
        try:
            current = board.get(pid)
            if current.get("state") != "pending":
                # Decided in the console while the prompt waited: that decision stands.
                decider, note = current.get("approver"), "décidé dans la console"
                yes = current["state"] == "approved"
            else:
                yes = answer in YES
                note = "" if yes else "refusé au terminal"
                board.decide(pid, yes, operator, note)
                decider = operator
        except HqError as exc:
            report.append(_entry(item, **fields, outcome="not-run", note=str(exc)))
            continue

        if yes:
            approve(proposal, decider)
        else:
            reject(proposal, decider, note)
        outcome = "approved" if may_run(proposal, threshold) else "rejected"
        if outcome == "approved":
            failed = _carry_out(execute, order, target)
            if failed:
                outcome, note = "not-run", " ; ".join(filter(None, [note, failed]))
        report.append(_entry(item, **fields, outcome=outcome, decider=decider, note=note))
    return report


def model_planner(client, *, limit=8):
    """A planner backed by a model. ``client(prompt)`` returns the model's text (see
    ``bench/proposer_llm.http_client``). The model sees the objective and the catalogue and answers
    order ids; anything it names outside the catalogue is dropped by ``run_turn``."""
    from bench.proposer_llm import parse_candidates

    def plan(objective, catalogue):
        menu = "\n".join(
            f"- {o.id}{f':<{o.target}>' if o.target else ''}: {o.label}" for o in catalogue.values()
        )
        prompt = (
            "You advise the commander of a network defence. Objective: "
            f"{objective}\nAvailable orders:\n{menu}\n"
            f"Hosts: {', '.join(HOSTS)}. Zones: {', '.join(ZONES)}.\n"
            "Reply with ONLY a JSON array of orders, written id or id:target, in execution "
            "order, and nothing else."
        )
        return parse_candidates(client(prompt), limit)

    return plan


_MARKS = {"done": "✓", "approved": "✓", "rejected": "✗", "not-run": "!", "dropped": "·"}
_OUTCOMES = {
    "done": "exécuté (pilote automatique)",
    "approved": "approuvé",
    "rejected": "rejeté",
    "not-run": "non exécuté",
    "dropped": "écarté",
}
QUIT = frozenset({"", "q", "quit", "quitter", "exit"})


def format_report(report):
    """The turn's after-action report, one line per order."""
    lines = []
    for entry in report:
        what = entry["action"] or entry["order"]
        who = f" par {entry['decider']}" if entry["decider"] not in (None, "autopilot") else ""
        note = f" ({entry['note']})" if entry["note"] else ""
        lines.append(
            f"  {_MARKS[entry['outcome']]} {entry['level'] or '-':<8} {what} : "
            f"{_OUTCOMES[entry['outcome']]}{who}{note}"
        )
    return "\n".join(lines) or "  (aucun ordre proposé)"


def _answer(read, prompt):
    """The général's answer; a closed input is a no, never a yes."""
    try:
        return read(prompt)
    except EOFError:
        return ""


def repl(
    *,
    read,
    write,
    plan,
    orders,
    board,
    operator,
    threshold=DEFAULT_THRESHOLD,
    execute=None,
    watch=None,
    budget_s=None,
):
    """The interactive loop: one turn per objective, until an empty line or ``quitter``."""
    approve(draft("check", OrderLevel.MANEUVER, ""), operator)  # fail fast on a machine id
    write(f"Général {operator} — seuil d'autonomie {threshold.name}. Objectif vide pour quitter.")
    while True:
        try:
            objective = read("objectif> ").strip()
        except EOFError:
            break
        if objective.lower() in QUIT:
            break
        issued_before = getattr(execute, "issued_at", None)
        report = run_turn(
            objective,
            plan=plan,
            orders=orders,
            board=board,
            ask=lambda prompt: _answer(read, prompt),
            operator=operator,
            threshold=threshold,
            execute=execute,
        )
        write("Compte rendu :")
        write(format_report(report))
        issued = getattr(execute, "issued_at", None)
        if watch is not None and issued is not None and issued != issued_before:
            write(format_reactivity(watch(issued), budget_s=budget_s))
