"""What the terminal général shows at launch (ARM-109, ARM-111): the emblem, the product name and
one proverb from ``bench/proverbs.yaml``, with where it comes from."""

import random
from dataclasses import dataclass
from pathlib import Path

import yaml

PROVERBS = Path(__file__).with_name("proverbs.yaml")
THEMES = frozenset(
    {
        "guerre",
        "strategie",
        "deploiement",
        "renseignement",
        "initiative",
        "adversaire",
        "alliance",
        "resilience",
        "sagesse",
    }
)

#: The emblem in text: the spider (ngam) inside the lozenge (ndop), as on the site's logo.
EMBLEM = r"""
            /\
      \    /  \    /
       \  / () \  /
     ---<   )(   >---
       /  \ () /  \
      /    \  /    \
            \/
""".strip("\n")


@dataclass(frozen=True)
class Proverb:
    id: str
    theme: str
    text: str
    meaning: str
    attribution: str


def load_proverbs(path=PROVERBS):
    """Read the proverb list; refuse an entry without its text, meaning or attribution."""
    entries = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    proverbs = []
    for entry in entries:
        proverb = Proverb(**entry)
        missing = [name for name, value in vars(proverb).items() if not str(value).strip()]
        if missing:
            raise ValueError(f"proverbe {proverb.id!r} incomplet : {', '.join(missing)}")
        if proverb.theme not in THEMES:
            raise ValueError(f"proverbe {proverb.id!r} : thème inconnu {proverb.theme!r}")
        proverbs.append(proverb)
    if not proverbs:
        raise ValueError(f"aucun proverbe dans {path}")
    return proverbs


def format_banner(proverb):
    """The launch banner: emblem, name, the proverb, what it means and where it comes from."""
    return "\n".join(
        [
            EMBLEM,
            "",
            "shù · terminal du général",
            "",
            f"« {proverb.text} »",
            f"  {proverb.meaning}",
            f"  — {proverb.attribution}",
            "",
        ]
    )


def launch_banner(rng=None, path=PROVERBS):
    """The banner with one proverb drawn at random (``rng`` makes the draw reproducible)."""
    return format_banner((rng or random).choice(load_proverbs(path)))
