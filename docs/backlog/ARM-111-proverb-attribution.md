### ARM-111 — Proverbs name where they come from, and the list widens

**Type:** feature  ·  **Repos:** armee-ia  ·
**Dependencies:** ARM-109 (launch banner) — merged  ·  **Size:** S

#### Why

ARM-109 showed each proverb with a web source and its address, and kept only the six proverbs
read on one site. The owner wants the banner to say where a proverb comes from, the way a book of
proverbs does, without links, and a wider base of real proverbs from Cameroon and Africa.

#### Decision

- **An attribution, not a source.** Each entry has `attribution`: the people when it is known
  ("Proverbe bamiléké"), the continent when it is not ("Proverbe africain"), or the author when
  there is one ("Amadou Hampâté Bâ"). The `source` and `url` fields are gone; the banner ends
  with `— <attribution>` and shows no link.
- **A wider list.** 22 proverbs: the 13 Bamiléké proverbs the owner gathered (war, strategy,
  deployment, intelligence, resilience), widely known African proverbs on alliance, conflict and
  the adversary, and one quotation from Amadou Hampâté Bâ. Themes grow to `guerre`, `strategie`,
  `deploiement`, `renseignement`, `initiative`, `adversaire`, `alliance`, `resilience`, `sagesse`.
- **Attribute no more precisely than is known.** A proverb whose people is not known is
  "Proverbe africain", never assigned to a people by guess.

#### Acceptance criteria

- [x] Every proverb has text, meaning, a known theme and an attribution; an entry missing one is
      refused with a message naming it.
- [x] The banner shows the proverb, its meaning and `— <attribution>`, and no link.
- [x] Tests cover each criterion above.

#### Out of scope

- The product site's proverb section (its own repository and task).
- Proverbs in Ghomala' spelling; a proverb chosen for the order at hand during a turn.
