"""The `shu` command (ARM-107): one command that opens the terminal général with the options of
`python -m bench general`. No network, no model and no hq: the général's handler is replaced by a
spy that records the parsed arguments, or the loop is interrupted before it reaches hq.
"""

import tomllib
from importlib import import_module
from pathlib import Path

import pytest

from bench import run

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def spy(monkeypatch):
    calls = []

    def fake_general(args):
        calls.append(args)
        return 0

    monkeypatch.setattr(run, "cmd_general", fake_general)
    return calls


def _options(parser):
    return {opt for action in parser._actions for opt in action.option_strings}


def test_shu_is_declared_as_a_console_script():
    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "scripts"
    ]
    module, _, attr = scripts["shu"].partition(":")
    assert callable(getattr(import_module(module), attr))


def test_shu_with_no_argument_runs_the_general_with_its_defaults(spy):
    assert run.shu([]) == 0
    (args,) = spy
    assert (args.hq, args.operator, args.threshold) == (
        "http://localhost:8081",
        "general-terminal",
        "MANEUVER",
    )
    assert args.plan is None


def test_shu_help_is_headed_shu_and_exits_zero(capsys):
    with pytest.raises(SystemExit) as exit_:
        run.shu(["--help"])
    assert exit_.value.code == 0
    assert capsys.readouterr().out.startswith("usage: shu")


def test_shu_and_bench_general_offer_the_same_options():
    general = run.build_parser()._subparsers._group_actions[0].choices["general"]
    assert _options(run.build_shu_parser()) == _options(general)


def test_shu_help_points_to_the_bench_commands(capsys):
    with pytest.raises(SystemExit):
        run.shu(["--help"])
    assert "python -m bench --help" in capsys.readouterr().out


def test_shu_passes_every_option_through_unchanged(spy):
    argv = [
        "--hq",
        "http://hq:9000",
        "--operator",
        "general-vincent",
        "--threshold",
        "CONTAIN",
        "--plan",
        "contain-foothold:ws2",
        "--command-file",
        "/tmp/orders",
        "--events-dir",
        "/tmp/events",
    ]
    run.shu(argv)
    run.main(["general", *argv])
    shu_args, bench_args = spy
    assert vars(shu_args) == {k: v for k, v in vars(bench_args).items() if k in vars(shu_args)}
    assert shu_args.command_file == "/tmp/orders" and shu_args.events_dir == "/tmp/events"


def test_an_unknown_option_is_refused_with_exit_2(spy):
    with pytest.raises(SystemExit) as exit_:
        run.shu(["--nope"])
    assert exit_.value.code == 2
    assert spy == []


def test_a_refusal_reads_the_same_under_both_commands(capsys):
    argv = ["--operator", "autopilot", "--plan", "contain-foothold:ws2"]
    codes = [run.shu(argv), run.main(["general", *argv])]
    err = capsys.readouterr().err.splitlines()
    assert codes == [2, 2]
    assert len(err) == 2 and err[0] == err[1] and err[0].startswith("général refusé")


@pytest.mark.parametrize("command", ["shu", "bench"])
def test_ctrl_c_at_the_prompt_exits_130_without_a_traceback(monkeypatch, capsys, command):
    def interrupted(args, plan):
        raise KeyboardInterrupt

    monkeypatch.setattr(run, "_general_loop", interrupted)
    argv = ["--plan", "contain-foothold:ws2"]
    code = run.shu(argv) if command == "shu" else run.main(["general", *argv])
    out = capsys.readouterr()
    assert code == 130
    assert "Traceback" not in out.out + out.err


def test_bench_general_is_unchanged(spy):
    run.main(["general"])
    (args,) = spy
    assert (args.hq, args.operator, args.threshold, args.plan) == (
        "http://localhost:8081",
        "general-terminal",
        "MANEUVER",
        None,
    )
    assert args.command_file.endswith(
        "lab/real/runtime-real/control/" + run.compose_file.COMMAND_FILE
    )
    assert args.events_dir.endswith("lab/real/runtime-real/events")
