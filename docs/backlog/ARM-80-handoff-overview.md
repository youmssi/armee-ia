### ARM-80 — document de reprise : la vue d'ensemble du projet

**Type:** docs  ·  **Repos:** armee-ia  ·  **Dependencies:** —  ·  **Size:** XS

#### Pourquoi

Le contexte du projet (cap, roadmap, décisions, règles de travail, ressources) était réparti
entre plusieurs sources (vision, ADR, backlog, règles d'agent) et, pour le process opératoire,
seulement dans la mémoire de travail de la session. Il manquait **un point d'entrée unique**
pour reprendre le projet avec tout le contexte.

#### Quoi

- **`docs/HANDOFF.md`** — un document de reprise qui relie le tout : le projet en une page, le
  dépôt et les accès, l'ordre de lecture, la vision (les 4 notes de cap), la roadmap (les 4
  arcs), les 28 ADR, l'architecture, le playbook (hygiène, branches, portes, CI, terrain),
  l'état courant et les prochaines étapes, et la liste des ressources de référence.

Le document pointe vers les sources déjà consignées (il ne les duplique pas) et ajoute le
process opératoire qui n'était nulle part ailleurs.

#### Acceptance

- `docs/HANDOFF.md` présent, à jour (Arc A bouclé), et sans aucune trace d'outil.
- Référencé depuis le tableau du backlog.
