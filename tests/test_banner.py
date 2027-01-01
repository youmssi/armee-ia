"""The launch banner of the terminal général (ARM-109): the emblem, the name and one sourced
proverb from bench/proverbs.yaml."""

import random

import pytest

from bench import run
from bench.banner import EMBLEM, format_banner, launch_banner, load_proverbs


def test_every_proverb_carries_its_text_meaning_and_source():
    proverbs = load_proverbs()
    assert len(proverbs) >= 6
    assert len({p.id for p in proverbs}) == len(proverbs)
    for p in proverbs:
        assert p.text and p.meaning and p.source and p.url.startswith("https://")


def test_the_banner_shows_the_emblem_the_name_and_the_proverb_with_its_source():
    proverb = load_proverbs()[0]
    banner = format_banner(proverb)
    assert banner.startswith(EMBLEM)
    assert "shù" in banner
    assert f"« {proverb.text} »" in banner
    assert proverb.meaning in banner and proverb.source in banner and proverb.url in banner


def test_the_proverb_is_drawn_from_the_list_and_the_draw_can_be_reproduced():
    texts = {p.text for p in load_proverbs()}
    first, again = launch_banner(random.Random(7)), launch_banner(random.Random(7))
    assert first == again
    assert any(f"« {t} »" in first for t in texts)


def test_a_proverb_without_a_source_is_refused(tmp_path):
    bad = tmp_path / "proverbs.yaml"
    bad.write_text(
        "- {id: x, theme: strategie, text: t, meaning: m, source: '', url: 'https://a'}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="incomplet"):
        load_proverbs(bad)


def test_a_proverb_with_an_unknown_theme_or_no_https_source_is_refused(tmp_path):
    bad = tmp_path / "proverbs.yaml"
    bad.write_text(
        "- {id: x, theme: autre, text: t, meaning: m, source: s, url: 'https://a'}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="thème"):
        load_proverbs(bad)
    bad.write_text(
        "- {id: x, theme: strategie, text: t, meaning: m, source: s, url: 'http://a'}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="https"):
        load_proverbs(bad)


def test_the_general_shows_the_banner_before_its_prompt(monkeypatch, capsys):
    order = []
    monkeypatch.setattr("bench.general.repl", lambda **kw: order.append("prompt"))
    monkeypatch.setattr(
        "bench.banner.launch_banner", lambda *a, **k: order.append("banner") or "BANNER"
    )
    assert run.shu(["--plan", "contain-foothold:ws2"]) == 0
    assert order == ["banner", "prompt"]
    assert capsys.readouterr().out.startswith("BANNER")
