### ARM-109 — The général opens with the emblem and a sourced proverb

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-107 (`shu` command), ARM-108 (product named shù) — merged  ·  **Size:** S

#### Why

The owner wants `shu` to open like the product it is: its emblem, its name, and a Grassfields
proverb on war, strategy or wisdom, each time with where it comes from, as on the product site.
Today the général opens on one line of settings.

#### Decision

- **One list, in the repository.** `bench/proverbs.yaml` holds the proverbs: text as read, meaning,
  theme, source (site, article, date) and its https address. The loader refuses an entry without
  one of them, with an unknown theme, or with a source that is not https.
- **Only what was read at its source.** Six proverbs, read on afrolegends.com on 1 January 2027.
  That site calls them "Bamiléké" without naming the language, so the banner says "Proverbe
  bamiléké" and none is claimed as Ghomala'. Proverbs received without a readable source (the
  Nùfī list) stay out until a speaker or a written source confirms them.
- **The emblem in text.** The site's logo, the spider (ngam) in the lozenge (ndop), drawn in plain
  characters so it shows in any terminal.
- **Where.** `_general_loop` prints the banner before the prompt, so `shu` and
  `python -m bench general` open the same way. One proverb is drawn at random per launch.

#### Behaviour

| Where | Before | After |
|---|---|---|
| `shu` / `python -m bench general` | `Général … — seuil d'autonomie …` | the emblem, `shù · terminal du général`, one proverb with its meaning and source, then the same line |

#### Acceptance criteria

- [x] Every proverb in `bench/proverbs.yaml` has text, meaning, a known theme, a source and an
      https address; an entry missing one is refused with a message naming it.
- [x] The banner shows the emblem, the name shù, the proverb in quotes, its meaning, its source
      and its address.
- [x] The proverb is drawn from the list; a seeded draw is reproducible.
- [x] The banner comes before the général's prompt, under both commands.
- [x] Tests cover each criterion above.

#### Out of scope

- A proverb chosen for the order or theme at hand during a turn (a later story if wanted).
- Colour, a richer terminal display (still the owner's choice, ARM-84), and an English banner.
- Proverbs in Ghomala' with their own spelling: they come in once a speaker or a written source
  confirms them.
