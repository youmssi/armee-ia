"""The terminal general (ARM-84, ADR-030): the général gives an objective, the AI drafts a strategy
from the order catalogue, the autonomy gate (ADR-029) routes each order, and the human approves or
rejects the escalated ones at the prompt. Tested with a scripted planner, a scripted operator and an
in-memory board: no model, no hq, no lab.
"""

import pytest

from bench.command import OrderLevel
from bench.general import HqError, load_orders, run_turn


class FakeBoard:
    """An in-memory stand-in for hq's command board, with hq's own server-side rules."""

    def __init__(self, *, down=False, refuse=False):
        self.proposals, self.down, self.refuse = [], down, refuse

    def post(self, proposal):
        if self.down:
            raise HqError("hq injoignable")
        # Like hq: a proposal never arrives decided.
        state = "pending" if proposal["route"] == "escalate" else "done"
        item = {**proposal, "id": f"t{len(self.proposals) + 1}", "state": state, "approver": ""}
        self.proposals.append(item)
        return item

    def get(self, pid):
        return next(p for p in self.proposals if p["id"] == pid)

    def decide(self, pid, approve, approver, note=""):
        if self.refuse:
            raise HqError("hq a refusé la décision")
        item = self.get(pid)
        item.update(state="approved" if approve else "rejected", approver=approver, note=note)
        return item


def _plan(*ids):
    calls = []

    def plan(objective, catalogue):
        calls.append((objective, catalogue))
        return list(ids)

    plan.calls = calls
    return plan


def _operator(*answers):
    asked = []
    replies = iter(answers)

    def ask(prompt):
        asked.append(prompt)
        return next(replies)

    ask.asked = asked
    return ask


ORDERS = load_orders()


def _turn(plan, *, ask=None, board=None, operator="general-vincent"):
    return run_turn(
        "contenir le pivot par ws2",
        plan=plan,
        orders=ORDERS,
        board=board if board is not None else FakeBoard(),
        ask=ask or _operator(),
        operator=operator,
    )


def test_the_catalogue_names_each_order_with_its_level():
    assert ORDERS["contain-foothold"].level == OrderLevel.CONTAIN
    assert ORDERS["isolate-zone"].level == OrderLevel.MANEUVER
    assert ORDERS["inscribe-doctrine"].level == OrderLevel.DOCTRINE


def test_orders_below_the_threshold_run_without_asking():
    ask = _operator()
    report = _turn(_plan("report-decoy", "contain-foothold"), ask=ask)
    assert [r["outcome"] for r in report] == ["done", "done"]
    assert [r["decider"] for r in report] == ["autopilot", "autopilot"]
    assert ask.asked == []


def test_an_escalated_order_waits_for_the_operator_and_runs_on_yes():
    board = FakeBoard()
    ask = _operator("o")
    (entry,) = _turn(_plan("isolate-zone"), ask=ask, board=board)
    assert len(ask.asked) == 1
    assert entry["outcome"] == "approved"
    assert entry["decider"] == "general-vincent"
    assert board.proposals[0]["state"] == "approved"


@pytest.mark.parametrize("answer", ["n", "", "peut-être"])
def test_anything_but_yes_rejects_and_the_order_does_not_run(answer):
    board = FakeBoard()
    (entry,) = _turn(_plan("isolate-zone"), ask=_operator(answer), board=board)
    assert entry["outcome"] == "rejected"
    assert board.proposals[0]["state"] == "rejected"


def test_the_level_comes_from_the_catalogue_never_from_the_planner():
    # The planner only names orders; it has no way to label one as harmless.
    board = FakeBoard()
    (entry,) = _turn(_plan("isolate-zone"), ask=_operator("n"), board=board)
    assert entry["level"] == "MANEUVER"
    assert board.proposals[0]["route"] == "escalate"


def test_the_planner_sees_the_objective_and_the_catalogue_only():
    plan = _plan("report-decoy")
    _turn(plan)
    ((objective, catalogue),) = plan.calls
    assert objective == "contenir le pivot par ws2"
    assert set(catalogue) == set(ORDERS)


def test_an_order_outside_the_catalogue_is_dropped_and_reported():
    board = FakeBoard()
    (entry,) = _turn(_plan("rm -rf /"), board=board)
    assert entry["outcome"] == "dropped"
    assert board.proposals == []


def test_an_escalated_order_does_not_run_when_hq_is_unreachable():
    ask = _operator()
    (entry,) = _turn(_plan("isolate-zone"), ask=ask, board=FakeBoard(down=True))
    assert entry["outcome"] == "not-run"
    assert ask.asked == []  # nothing to approve without hq's record


def test_a_reflex_still_runs_when_hq_is_unreachable():
    (entry,) = _turn(_plan("contain-foothold"), board=FakeBoard(down=True))
    assert entry["outcome"] == "done"
    assert "hq" in entry["note"]


def test_an_approval_hq_refuses_does_not_run():
    (entry,) = _turn(_plan("isolate-zone"), ask=_operator("o"), board=FakeBoard(refuse=True))
    assert entry["outcome"] == "not-run"


def test_a_decision_taken_in_the_console_meanwhile_wins_over_the_prompt():
    board = FakeBoard()

    def ask(prompt):
        board.decide("t1", True, "general-console")  # the console approved while we waited
        return "n"

    (entry,) = _turn(_plan("isolate-zone"), ask=ask, board=board)
    assert entry["outcome"] == "approved"
    assert entry["decider"] == "general-console"


@pytest.mark.parametrize("machine", ["ai", "engine", "autopilot", ""])
def test_the_terminal_refuses_to_act_as_a_machine(machine):
    with pytest.raises(ValueError):
        _turn(_plan("report-decoy"), operator=machine)


def test_a_scripted_turn_is_deterministic():
    first = _turn(_plan("report-decoy", "isolate-zone", "bogus"), ask=_operator("o"))
    second = _turn(_plan("report-decoy", "isolate-zone", "bogus"), ask=_operator("o"))
    assert first == second


def test_the_model_planner_asks_for_catalogue_ids_and_keeps_its_order():
    from bench.general import model_planner

    prompts = []

    def client(prompt):
        prompts.append(prompt)
        return 'Voici : ["contain-foothold", "isolate-zone"]'

    plan = model_planner(client)
    assert plan("contenir le pivot", ORDERS) == ["contain-foothold", "isolate-zone"]
    assert "contenir le pivot" in prompts[0]
    assert all(order_id in prompts[0] for order_id in ORDERS)


def test_the_repl_runs_a_turn_per_objective_and_prints_the_report():
    from bench.general import repl

    lines = iter(["contenir le pivot", "o", "quitter"])
    out = []
    repl(
        read=lambda prompt: next(lines),
        write=out.append,
        plan=_plan("contain-foothold", "isolate-zone"),
        orders=ORDERS,
        board=FakeBoard(),
        operator="general-vincent",
    )
    text = "\n".join(out)
    assert "Isoler le point d'appui compromis" in text
    assert "Isoler la zone compromise" in text
    assert "general-vincent" in text


def test_a_closed_input_at_the_prompt_is_a_no():
    from bench.general import repl

    lines = iter(["contenir le pivot"])

    def read(prompt):
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    board = FakeBoard()
    repl(
        read=read,
        write=lambda _: None,
        plan=_plan("isolate-zone"),
        orders=ORDERS,
        board=board,
        operator="general-vincent",
    )
    assert board.proposals[0]["state"] == "rejected"
