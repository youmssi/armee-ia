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


def _turn(plan, *, ask=None, board=None, operator="general-vincent", execute=None):
    return run_turn(
        "contenir le pivot par ws2",
        plan=plan,
        orders=ORDERS,
        board=board if board is not None else FakeBoard(),
        ask=ask or _operator(),
        operator=operator,
        execute=execute,
    )


def test_the_catalogue_names_each_order_with_its_level():
    assert ORDERS["contain-foothold"].level == OrderLevel.CONTAIN
    assert ORDERS["isolate-zone"].level == OrderLevel.MANEUVER
    assert ORDERS["inscribe-doctrine"].level == OrderLevel.DOCTRINE


def test_orders_below_the_threshold_run_without_asking():
    ask = _operator()
    report = _turn(_plan("report-decoy", "contain-foothold:ws2"), ask=ask)
    assert [r["outcome"] for r in report] == ["done", "done"]
    assert [r["decider"] for r in report] == ["autopilot", "autopilot"]
    assert ask.asked == []


def test_an_escalated_order_waits_for_the_operator_and_runs_on_yes():
    board = FakeBoard()
    ask = _operator("o")
    (entry,) = _turn(_plan("isolate-zone:office"), ask=ask, board=board)
    assert len(ask.asked) == 1
    assert entry["outcome"] == "approved"
    assert entry["decider"] == "general-vincent"
    assert board.proposals[0]["state"] == "approved"


@pytest.mark.parametrize("answer", ["n", "", "peut-être"])
def test_anything_but_yes_rejects_and_the_order_does_not_run(answer):
    board = FakeBoard()
    (entry,) = _turn(_plan("isolate-zone:office"), ask=_operator(answer), board=board)
    assert entry["outcome"] == "rejected"
    assert board.proposals[0]["state"] == "rejected"


def test_the_level_comes_from_the_catalogue_never_from_the_planner():
    # The planner only names orders; it has no way to label one as harmless.
    board = FakeBoard()
    (entry,) = _turn(_plan("isolate-zone:office"), ask=_operator("n"), board=board)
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
    (entry,) = _turn(_plan("isolate-zone:office"), ask=ask, board=FakeBoard(down=True))
    assert entry["outcome"] == "not-run"
    assert ask.asked == []  # nothing to approve without hq's record


def test_a_reflex_still_runs_when_hq_is_unreachable():
    (entry,) = _turn(_plan("contain-foothold:ws2"), board=FakeBoard(down=True))
    assert entry["outcome"] == "done"
    assert "hq" in entry["note"]


def test_an_approval_hq_refuses_does_not_run():
    (entry,) = _turn(_plan("isolate-zone:office"), ask=_operator("o"), board=FakeBoard(refuse=True))
    assert entry["outcome"] == "not-run"


def test_a_decision_taken_in_the_console_meanwhile_wins_over_the_prompt():
    board = FakeBoard()

    def ask(prompt):
        board.decide("t1", True, "general-console")  # the console approved while we waited
        return "n"

    (entry,) = _turn(_plan("isolate-zone:office"), ask=ask, board=board)
    assert entry["outcome"] == "approved"
    assert entry["decider"] == "general-console"


@pytest.mark.parametrize("machine", ["ai", "engine", "autopilot", ""])
def test_the_terminal_refuses_to_act_as_a_machine(machine):
    with pytest.raises(ValueError):
        _turn(_plan("report-decoy"), operator=machine)


def test_a_scripted_turn_is_deterministic():
    first = _turn(_plan("report-decoy", "isolate-zone:office", "bogus"), ask=_operator("o"))
    second = _turn(_plan("report-decoy", "isolate-zone:office", "bogus"), ask=_operator("o"))
    assert first == second


def test_the_model_planner_asks_for_catalogue_ids_and_keeps_its_order():
    from bench.general import model_planner

    prompts = []

    def client(prompt):
        prompts.append(prompt)
        return 'Voici : ["contain-foothold:ws2", "isolate-zone:office"]'

    plan = model_planner(client)
    assert plan("contenir le pivot", ORDERS) == ["contain-foothold:ws2", "isolate-zone:office"]
    assert "contenir le pivot" in prompts[0]
    assert all(order_id in prompts[0] for order_id in ORDERS)


def test_the_repl_runs_a_turn_per_objective_and_prints_the_report():
    from bench.general import repl

    lines = iter(["contenir le pivot", "o", "quitter"])
    out = []
    repl(
        read=lambda prompt: next(lines),
        write=out.append,
        plan=_plan("contain-foothold:ws2", "isolate-zone:office"),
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
        plan=_plan("isolate-zone:office"),
        orders=ORDERS,
        board=board,
        operator="general-vincent",
    )
    assert board.proposals[0]["state"] == "rejected"


# --- ARM-85 (ADR-031): an order that runs reaches the guards ------------------------------------

from lab.shared.topology import HOSTS  # noqa: E402


def _addresses(*hosts):
    return sorted(ip for h in hosts for ip in HOSTS[h]["addresses"].values())


def test_an_order_that_needs_a_target_without_one_is_dropped():
    (entry,) = _turn(_plan("contain-foothold"))
    assert entry["outcome"] == "dropped"


@pytest.mark.parametrize(
    "item", ["contain-foothold:nowhere", "isolate-zone:ws2", "report-decoy:ws2"]
)
def test_a_target_the_terrain_does_not_know_or_the_order_does_not_take_is_dropped(item):
    (entry,) = _turn(_plan(item))
    assert entry["outcome"] == "dropped"


def test_containing_a_host_isolates_it_and_its_addresses():
    from bench.general import isolation_for

    order = isolation_for(ORDERS["contain-foothold"], "ws2")
    assert order == {"sources": _addresses("ws2"), "hosts": ["ws2"]}


def test_isolating_a_zone_isolates_every_host_that_stands_in_it():
    from bench.general import isolation_for

    order = isolation_for(ORDERS["isolate-zone"], "office")
    in_office = sorted(h for h, v in HOSTS.items() if "office" in v["addresses"])
    assert order["hosts"] == in_office
    assert order["sources"] == sorted(
        v["addresses"]["office"] for h, v in HOSTS.items() if "office" in v["addresses"]
    )


def test_a_report_order_gives_the_guards_nothing_to_do():
    from bench.general import isolation_for

    assert isolation_for(ORDERS["report-decoy"], None) is None


def test_the_command_file_keeps_every_order_given(tmp_path):
    import json

    from bench.general import CommandFile

    path = tmp_path / "command.json"
    orders = CommandFile(path)
    orders.add({"sources": ["10.66.2.22"], "hosts": ["ws2"]})
    orders.add({"sources": ["10.66.2.21", "10.66.2.22"], "hosts": ["ws1"]})
    written = json.loads(path.read_text())
    assert written["sources"] == ["10.66.2.21", "10.66.2.22"]
    assert written["hosts"] == ["ws1", "ws2"]


def _executor():
    given = []

    def execute(order, target):
        given.append((order.id, target))

    execute.given = given
    return execute


def test_a_reflex_reaches_the_guards_at_once():
    execute = _executor()
    _turn(_plan("contain-foothold:ws2"), execute=execute)
    assert execute.given == [("contain-foothold", "ws2")]


def test_an_escalated_order_reaches_the_guards_only_once_approved():
    rejected, approved = _executor(), _executor()
    _turn(_plan("isolate-zone:office"), ask=_operator("n"), execute=rejected)
    _turn(_plan("isolate-zone:office"), ask=_operator("o"), execute=approved)
    assert rejected.given == []
    assert approved.given == [("isolate-zone", "office")]


def test_an_order_the_guards_never_received_is_reported_not_run():
    def broken(order, target):
        raise OSError("read-only file system")

    (entry,) = _turn(_plan("isolate-zone:office"), ask=_operator("o"), execute=broken)
    assert entry["outcome"] == "not-run"
    assert "read-only" in entry["note"]


def test_the_board_names_the_target():
    board = FakeBoard()
    _turn(_plan("contain-foothold:ws2"), board=board)
    assert board.proposals[0]["action"] == "Isoler le point d'appui compromis (ws2)"


def test_the_prompt_names_the_hosts_the_guards_would_cut_off():
    ask = _operator("n")
    _turn(_plan("isolate-zone:vault"), ask=ask)
    in_vault = sorted(h for h, v in HOSTS.items() if "vault" in v["addresses"])
    assert all(host in ask.asked[0] for host in in_vault)


# --- ARM-87: reactivity, from the général's order to the guards' packet filter ------------------


def test_each_order_written_carries_its_issue_time(tmp_path):
    import json

    from bench.general import CommandFile

    orders = CommandFile(tmp_path / "command.json", clock=lambda: 100.0)
    orders.add({"sources": ["10.66.2.22"], "hosts": ["ws2"]})
    assert json.loads((tmp_path / "command.json").read_text())["issued_at"] == 100.0
    assert orders.issued_at == 100.0


def _report(path, host, issued, reaction):
    import json

    with open(path / f"guard-{host}.jsonl", "a", encoding="utf-8") as fh:
        event = {"type": "order_enforced", "host": host, "issued_at": issued}
        fh.write(json.dumps({**event, "reaction_s": reaction}) + "\n")


def test_reactivity_is_the_slowest_guard_to_enforce_this_order(tmp_path):
    from bench.general import reactivity

    _report(tmp_path, "db", 90.0, 4.0)  # an older order: not this one
    _report(tmp_path, "db", 100.0, 0.2)
    _report(tmp_path, "ws1", 100.0, 0.3)
    (tmp_path / "web.jsonl").write_text('{"type": "auth_ok"}\n')  # other telemetry is ignored
    assert reactivity(tmp_path, 100.0) == {"hosts": {"db": 0.2, "ws1": 0.3}, "reaction_s": 0.3}


def test_no_guard_report_means_no_reactivity(tmp_path):
    from bench.general import reactivity

    assert reactivity(tmp_path, 100.0) == {"hosts": {}, "reaction_s": None}


def test_reactivity_is_graded_on_speed():
    from bench.general import grade_reactivity

    assert grade_reactivity(0.25, budget_s=1.0) == 0.8
    assert grade_reactivity(None, budget_s=1.0) is None


def test_the_terminal_reports_how_fast_the_guards_enforced(tmp_path):
    from bench.general import CommandFile, repl

    orders = CommandFile(tmp_path / "command.json", clock=lambda: 100.0)

    def watch(issued_at):
        assert issued_at == 100.0
        return {"hosts": {"db": 0.2}, "reaction_s": 0.2}

    lines = iter(["contenir le pivot", "quitter"])
    out = []
    repl(
        read=lambda prompt: next(lines),
        write=out.append,
        plan=_plan("contain-foothold:ws2"),
        orders=ORDERS,
        board=FakeBoard(),
        operator="general-vincent",
        execute=orders,
        watch=watch,
        budget_s=1.0,
    )
    text = "\n".join(out)
    assert "db 0,20 s" in text
    assert "0,83" in text  # 1.0 / (0.2 + 1.0)


def test_the_terminal_says_when_no_guard_confirmed(tmp_path):
    from bench.general import CommandFile, repl

    lines = iter(["contenir le pivot", "quitter"])
    out = []
    repl(
        read=lambda prompt: next(lines),
        write=out.append,
        plan=_plan("contain-foothold:ws2"),
        orders=ORDERS,
        board=FakeBoard(),
        operator="general-vincent",
        execute=CommandFile(tmp_path / "command.json", clock=lambda: 100.0),
        watch=lambda issued_at: {"hosts": {}, "reaction_s": None},
        budget_s=1.0,
    )
    assert "aucun garde" in "\n".join(out)


def test_a_stamp_the_guard_wrote_back_with_drifted_digits_still_matches(tmp_path):
    from bench.general import reactivity

    _report(tmp_path, "db", 1798728597.0782745, 0.069)  # as the guard wrote it
    assert reactivity(tmp_path, 1798728597.0782743)["hosts"] == {"db": 0.069}


# --- ARM-88: the général lifts an isolation it gave ----------------------------------------------


def test_lifting_an_isolation_is_a_manoeuvre_that_waits_for_the_general():
    assert ORDERS["release-host"].level == OrderLevel.MANEUVER
    assert ORDERS["release-host"].effect == "release"
    assert ORDERS["release-zone"].effect == "release"
    assert ORDERS["contain-foothold"].effect == "isolate"


def test_a_release_takes_the_host_back_out_of_the_command_file(tmp_path):
    import json

    from bench.general import CommandFile

    orders = CommandFile(tmp_path / "command.json", clock=lambda: 1.0)
    orders(ORDERS["contain-foothold"], "ws2")
    orders(ORDERS["contain-foothold"], "ws1")
    orders(ORDERS["release-host"], "ws2")
    written = json.loads((tmp_path / "command.json").read_text())
    assert written["hosts"] == ["ws1"]
    assert written["sources"] == _addresses("ws1")


def test_releasing_a_zone_lifts_every_host_in_it(tmp_path):
    import json

    from bench.general import CommandFile

    orders = CommandFile(tmp_path / "command.json", clock=lambda: 1.0)
    orders(ORDERS["isolate-zone"], "office")
    orders(ORDERS["release-zone"], "office")
    written = json.loads((tmp_path / "command.json").read_text())
    assert written["hosts"] == [] and written["sources"] == []


def test_the_prompt_says_which_hosts_a_release_frees():
    ask = _operator("n")
    _turn(_plan("release-host:ws2"), ask=ask)
    assert "libère ws2" in ask.asked[0]


def test_a_rejected_release_changes_nothing(tmp_path):
    execute = _executor()
    _turn(_plan("release-host:ws2"), ask=_operator("n"), execute=execute)
    assert execute.given == []
