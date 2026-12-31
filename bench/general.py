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

ORDERS_PATH = Path(__file__).with_name("orders.yaml")

#: Answers that mean yes at the prompt. Anything else, an empty line included, is a no.
YES = frozenset({"o", "oui", "y", "yes"})


@dataclass(frozen=True)
class Order:
    """One order the général may give, at its order level."""

    id: str
    label: str
    level: OrderLevel


def load_orders(path=ORDERS_PATH):
    """The order catalogue, by id."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {
        o["id"]: Order(id=o["id"], label=o["label"], level=OrderLevel[o["level"]])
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


def _prompt(order):
    return f"{order.level.name} · {order.label} — approuver ? [o/N] "


def run_turn(objective, *, plan, orders, board, ask, operator, threshold=DEFAULT_THRESHOLD):
    """One turn of the command loop: plan, route, ask, decide, report.

    ``plan(objective, catalogue)`` returns order ids; ``ask(prompt)`` returns the général's
    answer; ``board`` is hq's board (``HqBoard`` or a stand-in). Returns the report, one entry per
    order the planner named, in its order.
    """
    # Refuse to start as a machine: the same check the gate applies to every approval.
    approve(draft("check", OrderLevel.MANEUVER, ""), operator)

    report = []
    for order_id in plan(objective, dict(orders)):
        order = orders.get(order_id)
        if order is None:
            report.append(_entry(order_id, outcome="dropped", note="hors du catalogue"))
            continue

        proposal = draft(order.label, order.level, objective)
        routed = route(proposal.level, threshold)
        fields = {"label": order.label, "level": order.level.name, "route_": routed}
        posted = {
            "action": order.label,
            "level": order.level.name,
            "rationale": objective,
            "route": routed,
            "scenario": "terminal",
        }

        if routed == AUTO:
            note = ""
            try:
                board.post(posted)
            except HqError as exc:
                note = f"non consigné : {exc}"
            outcome = "done" if may_run(proposal, threshold) else "not-run"
            report.append(
                _entry(order_id, **fields, outcome=outcome, decider="autopilot", note=note)
            )
            continue

        try:
            pid = board.post(posted)["id"]
        except HqError as exc:
            report.append(_entry(order_id, **fields, outcome="not-run", note=str(exc)))
            continue

        answer = ask(_prompt(order)).strip().lower()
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
            report.append(_entry(order_id, **fields, outcome="not-run", note=str(exc)))
            continue

        if yes:
            approve(proposal, decider)
        else:
            reject(proposal, decider, note)
        outcome = "approved" if may_run(proposal, threshold) else "rejected"
        report.append(_entry(order_id, **fields, outcome=outcome, decider=decider, note=note))
    return report


def model_planner(client, *, limit=8):
    """A planner backed by a model. ``client(prompt)`` returns the model's text (see
    ``bench/proposer_llm.http_client``). The model sees the objective and the catalogue and answers
    order ids; anything it names outside the catalogue is dropped by ``run_turn``."""
    from bench.proposer_llm import parse_candidates

    def plan(objective, catalogue):
        menu = "\n".join(f"- {o.id}: {o.label}" for o in catalogue.values())
        prompt = (
            "You advise the commander of a network defence. Objective: "
            f"{objective}\nAvailable orders:\n{menu}\n"
            "Reply with ONLY a JSON array of order ids, in execution order, and nothing else."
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


def repl(*, read, write, plan, orders, board, operator, threshold=DEFAULT_THRESHOLD):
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
        report = run_turn(
            objective,
            plan=plan,
            orders=orders,
            board=board,
            ask=lambda prompt: _answer(read, prompt),
            operator=operator,
            threshold=threshold,
        )
        write("Compte rendu :")
        write(format_report(report))
