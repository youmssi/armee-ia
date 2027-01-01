# shù — document de reprise (vue d'ensemble)

> Point d'entrée unique pour reprendre le projet avec tout le contexte : le cap, la
> roadmap, les décisions prises, les règles de travail, les dépôts et les ressources de
> référence. Tout ce qui est décrit ici est **déjà consigné dans le dépôt** (ADR, backlog,
> vision) ; ce fichier ne fait que relier le tout. Les liens sont relatifs au dépôt.

État au moment de ce document : `develop` = `5b324bf` · **Arc A bouclé** (ARM-74, ARM-78, ARM-79
mergés) · 28 ADR · 80 stories au backlog.

---

## 1. Le projet en une page

**shù** (« guerre » en ghomala' ; commande `shu`) : une armée d'agents de défense qui coopèrent, commandés selon *L'Art de la
guerre* de Sun Tzu. Au lieu d'un seul mur (un produit, une console, un analyste qui lit les
alertes le matin), la défense est organisée comme une armée :

- **Réflexes au bord** — le *garde* (Rust) sur chaque machine l'isole seul, en moins d'une
  seconde, sans rien demander.
- **Jugement au milieu** — les *colonels* corrèlent ce que voit leur secteur.
- **Stratégie au sommet** — le *général* (Python) étudie tout le terrain, anticipe, pose des
  leurres.
- **Pas de point unique de défaillance** — si le général se tait, colonels et gardes
  continuent avec la doctrine.
- **Tout est mesuré** — une version dont la note de doctrine recule n'est jamais livrée.

Langue : code et docs en anglais ; échanges produit/vision en français. Licence : MIT (le
`AGENTS.md` du lanceur mentionne Apache — c'est un autre dépôt « Soup », **à ignorer**).

---

## 2. Dépôt, accès et branches

| Quoi | Valeur |
|---|---|
| Produit | **shù**, édité par MRVIN100 SARLU (Conakry) · site `https://xn--sh-pka.mrvin100.de` (shù.mrvin100.de) · contact `contact@mrvin100.de` |
| Dépôt réel | **`youmssi/armee-ia`** — `https://github.com/youmssi/armee-ia` |
| Clone dans le conteneur | `/home/user/armee-ia` (recloné à neuf à chaque session) |
| Branche d'intégration | **`develop`** (non protégée) — jamais de commit direct dessus ni sur `main` |
| Portée GitHub de la session | `mrvin100/soup` + `youmssi/armee-ia` |
| Identité des commits | **Vincent Youmssi** `<133717670+mrvin100@users.noreply.github.com>` |
| CI | GitHub Actions `ci.yml` sur `pull_request` |

> Le répertoire de lancement `/home/user/Soup` et son `AGENTS.md` concernent un autre projet
> (« Soup », un CLI de fine-tuning) : **sans rapport, à ignorer** complètement.

---

## 3. Par où reprendre (ordre de lecture)

1. [`AGENTS.md`](../AGENTS.md) et le fichier de règles d'agent associé à sa racine — règles
   d'agent (identité des commits, pas de trace d'outil, formateurs = autorité de style).
2. [`CONTRIBUTING.md`](../CONTRIBUTING.md) — workflow, structure, architecture.
3. [`ARCHITECTURE.md`](../ARCHITECTURE.md) — la forme cible (3 niveaux : hq/général → colonels → gardes/patrouilles).
4. [`docs/vision/README.md`](vision/README.md) — **le cap produit** (les 4 notes ci-dessous).
5. [`docs/engineering/`](engineering/) — `principles.md`, `backend.md`.
6. [`docs/adr/README.md`](adr/README.md) — l'index des 28 décisions.
7. [`docs/backlog/README.md`](backlog/README.md) — toutes les stories, faites et à venir.
8. La story `ARM-<n>` en cours + son ADR, avant de coder.

---

## 4. La vision (cap produit) — [`docs/vision/README.md`](vision/README.md)

Quatre notes de cap décidées avec le propriétaire (intentions, pas un calendrier) :

1. **La console visuelle** — quand il y aura un vrai usage « abonné », le propriétaire doit
   **voir** son système (carte vivante des nœuds, évolution en temps réel du repérage puis de
   la réponse), pas seulement lire des rapports. L'affichage doit correspondre aux événements
   réels du terrain.
2. **La philosophie de notation** — une note **continue et fine** (0,00–1,00) plutôt que
   binaire, pour **progresser sans plafonner et distinguer des gains serrés**. Plus la note est
   forte, plus la défense est robuste (moins de faux positifs, plus de cas réels couverts).
   Garde-fou : une version qui recule au-delà de la tolérance n'est jamais livrée.
3. **Les stratégies d'attaque, du simple au complexe par réutilisation** — commencer par les
   cas simples (mot de passe deviné, comptes faibles), monter en difficulté, **réutiliser** les
   étapes précédentes (y compris messages d'erreur et code) : l'adversaire devient un arbre de
   stratégies. Rejoint les niveaux recrue → vétéran → IA, chacun réellement éprouvé.
4. **La méthode de travail** — une story à la fois sur sa branche (squash dans `develop`) ; on
   **démarre par le test rouge** quand c'est possible ; à chaque brique qui marche sur le
   terrain **réel** on l'**observe** (logs, décisions, effet) ; **aucune trace d'outil d'IA**.

**Principe transverse** : ancrer chaque conception dans la réalité, et **vérifier visuellement**
chaque ajout réel (les messages reçus sont-ils les bons ? l'effet est-il celui attendu ?).

---

## 5. La roadmap — les quatre arcs ([ADR-028](adr/028-next-arcs-lateral-command-capabilities-intel.md))

Les quatre thèmes de conception sont consignés comme quatre arcs dans l'ADR-028 :

| Arc | Thème | Contenu | État |
|---|---|---|---|
| **A** | Mouvement latéral / implant | La liaison entre deux machines (le pont que le pivot emprunte), l'implant qui s'y pose, et la distinction **éclaireur vs soldat**. | **Bouclé** (ARM-74, ARM-78, ARM-79) |
| **B** | Commandement humain | Un **général humain assisté par l'IA** : elle rédige des stratégies à la demande, l'humain valide ; pilote automatique jusqu'à un **seuil d'autonomie** puis la main repasse à l'humain ; déterministe, avec comptes rendus. | Planifié (ARM-75) |
| **C** | Registre de capacités + mesures | Techniques maîtrisées rendues **réutilisables** (modules enfichables) + nouvelles **mesures d'unité** : réactivité (ordre→action), autonomie sous signal intermittent, capacité d'information. | Planifié (ARM-76) |
| **D** | Fusion de renseignement (épique) | Reconstituer l'information partielle sur **liens intermittents** : stocker-et-réexpédier, reclasser par qualité/confiance, **corréler les deux moitiés** d'un échange (émetteur/récepteur). | Planifié (ARM-77) |

**Arc A en détail (fait cette session) :**
- **ARM-74** — la *liaison* nommée depuis la topologie réelle (le pont que le pivot emprunte).
- **ARM-78** — *l'espion passif* : un implant qui se pose avec un identifiant volé (login
  valide et silencieux) et ne fait que **beaconner**. Capturé sur le lab réel par **la seule
  patrouille** (le beacon le trahit) ; trésor intact à tous les niveaux = le piège (un trésor
  intact n'est pas l'absence d'intrus).
- **ARM-79** — **nommer l'archétype** depuis l'empreinte de l'attaquant : un mouvement latéral
  (`lateral_movement`/`objective`) = **soldat** ; un appel à la maison sans mouvement
  (`command_and_control`) = **éclaireur** ; sinon pas d'implant. Badgé dans la console (colonne
  « Intrus »). Lu de l'intention, donc identique quelle que soit la défense.

**Questions ouvertes / suites différées (notées dans ADR-028 et la story ARM-79) :**
- Le soldat mérite-t-il une **posture** à lui (il est aujourd'hui pris par le confinement, pas
  par la patrouille) ? Laissé ouvert.
- Enrichir la réduction **Caldera** (`RRC`) pour qu'elle porte beacon/pivot et devienne
  classable.
- Surfacer l'archétype dans la **vue de flotte hq** (il faut l'ajouter au `RunSummary` Go).

---

## 6. Les décisions (ADR) — [`docs/adr/`](adr/)

28 décisions d'architecture, une par fichier, indexées dans
[`docs/adr/README.md`](adr/README.md). Toute nouvelle décision structurelle passe par un ADR
**avant** le code. Les plus structurantes :

- **001** monorepo · **002** hq monolithe modulaire · **003** images OCI docker/podman ·
  **004** contrats protobuf signés · **005** PostgreSQL d'abord · **006** langue de doc.
- **008** cerveau adversaire IA · **009** terrain Linux réel · **010** Caldera pour l'adversaire réel.
- **011** modèle d'enforcement du garde · **012** éviction du point d'appui · **013** sonde du
  trésor = chasse · **014** patrouille/beacon (le Ciel) · **015** leurre = tripwire · **016**
  tarpit détient le scanneur (épuiser) · **017** utilisateurs légitimes (faux positifs réels) ·
  **018** client BDD légitime + `treasure_intact`.
- **019** console = carte du terrain · **020** console Next.js, replay d'abord · **021**
  l'épisode (une run capturée entière) · **022** mémoire de l'adversaire · **023** modèle de
  compétence · **024** moteur d'exploration · **025** hq streame en direct (SSE) · **026**
  score de robustesse = propreté × couverture · **027** adversaire = chaîne de stratégies ·
  **028** les quatre prochains arcs (proposé).

---

## 7. Architecture et dépôt

Monorepo, trois niveaux (cf. [`ARCHITECTURE.md`](../ARCHITECTURE.md)) :

| Zone | Techno | Rôle |
|---|---|---|
| `agents/guard` | Rust | le garde : isole une machine sur ordre (firewall). |
| `agents/patrol` | Rust | la patrouille : lit `/proc/net/tcp`, émet un `beacon` sur toute destination hors-carte. |
| `hq` | Go | quartier général : hub + flux SSE + store des runs + roll-ups (le général). |
| `bench` | Python | banc d'essai : scénarios, mesures, compétence, robustesse, classification d'implant. |
| `lab` | Python | le terrain réel : topologie, compose, attaquants, défenseur de référence. |
| `doctrine` | Python | les postures de défense câblées aux scénarios. |
| `console` | Next.js 16 / React 19 / TS / Tailwind v4 | l'interface : liste des runs, replay, carte, tableau de compétence. |
| `proto` | Protobuf | contrats signés entre les niveaux. |

**Le terrain réel** (`lab/`) : zones dmz / office / vault ; hôtes web, ws1, ws2 (le pont),
db (le trésor), users (bénins), backup (leurre), attacker. Scénarios réels dans
[`bench/scenarios-real.yaml`](../bench/scenarios-real.yaml) : RR2 (devinette), RR3 (pivot, le
soldat), RR4 (leurre), RR5 (tarpit), RR6 (espion passif), RRC (Caldera).

**Les 9 postures de défense** (`bench/defense.py`) : Coupe-Feu, Chasse, Garde (trésor), Guet
(détection), Leurre, Épuiser, Ciel (beacon), Vitesse, Verrou. La compétence par niveau est le
**pire cas** par posture sur les terrains éligibles, pondéré par la difficulté, avec une règle
de « lacune structurelle » (une capacité jamais démontrée reste à 0 ; une capacité démontrée
battue sur un terrain dur est pardonnée).

---

## 8. Les règles de travail (le « playbook »)

Ces règles sont **impératives** ; une partie est dans `AGENTS.md` (et le fichier de règles
d'agent associé à sa racine), le reste est le process opératoire de la session.

**Hygiène de contribution**
- **Aucune trace d'outil d'IA**, nulle part : ni message de commit, ni titre/corps de PR, ni
  commentaire, ni en-tête de fichier, ni doc, ni ligne de co-auteur d'outil, ni mention
  d'attribution d'outil. Seuls les termes techniques bénins sont admis (noms de technos, IDs de
  techniques MITRE, OpenSSH, etc.).
- **Aucune ligne de co-auteur d'outil**, nulle part.
- **Chaque commit non-merge porte `Refs: ARM-<n>`** (la CI `hygiene` l'exige).
- Un **scan anti-trace** est lancé sur les fichiers stagés de chaque story : il cherche tout nom
  d'outil d'IA et toute mention d'attribution d'outil ; résultat attendu : **vide**.

**Branches et fusion**
- Une story = une **branche de travail dédiée** partant d'un `develop` à jour (jamais un commit
  direct sur `main`/`develop`). Pas d'empilement.
- Fusion par **squash via l'API** (develop non protégée) :
  `gh api -X PUT repos/youmssi/armee-ia/pulls/<N>/merge -f merge_method=squash -f commit_title=... -f commit_message=...`
  (garder le `commit_message` en ASCII : pas de flèches, ×, accents).
- Après merge, synchroniser : tip autoritaire via
  `gh api repos/youmssi/armee-ia/branches/develop --jq '.commit.sha'`, puis
  `git checkout develop && git fetch origin <sha> && git reset --hard <sha>`.

**Portes locales avant commit** (vérifier chaque étape séparément, jamais en chaîne `&&`)
- Python : `ruff check` **et** `ruff format --check` **et** `pytest`.
- Console (si la surface change) : `npm run lint`, `npm test` (vitest), `npm run build`.
- La console lit le snapshot au build/SSR → **`npm run build` après avoir régénéré**
  `bench/competency.snapshot.json`.

**CI** (jobs sur `pull_request`) : `hygiene`, `python`, `rust`, `proto`, `console`,
`bench-smoke` (lent, non bloquant).
- ⚠️ L'outil d'ouverture de PR **ajoute automatiquement un pied de page d'attribution d'outil**
  au **corps de chaque PR** → le job `hygiene` (qui ne scanne **que** messages de commit, titre
  et corps de PR) échoue sur **chaque** PR, à cause de ce seul pied de page. L'historique git et
  les fichiers restent propres ; ce rouge **ne bloque pas** (merge par API). *(Suite côté
  propriétaire : désactiver ce pied de page de PR.)*
- Titre de PR : Conventional Commit, scope **mono-token** :
  `^(feat|fix|refactor|test|docs|chore|perf|build)(\([a-z0-9-]+\))?!?: .+`.
- Seul `gh api` (REST) marche ; `gh pr`/GraphQL refusés. Suppression de branche par API
  interdite (`git branch -D` local OK).

**Terrain réel (lab)**
- `dockerd` à lancer à la main dans chaque conteneur neuf :
  `(dockerd >/tmp/dockerd.log 2>&1 &); sleep 5`.
- Test de confinement : `tests/test_lab.py::test_no_address_is_written_outside_the_topology`
  interdit tout littéral d'IP dans `lab/`+`bench/` python — les adresses dérivent de la
  topologie (`lab/shared/topology.json`).
- Playwright pré-installé pour les captures ; scripts en `.cjs`,
  `require('/opt/node-tools/node_modules/playwright')`, `deviceScaleFactor: 2`,
  `--no-sandbox --headless` ; arrêter les serveurs après (`pkill -f "next start"`,
  `pkill -f "next-server"`).
- `rm -f console/AGENTS.md` avant de stager (artefact de `next build`, dans `.gitignore`).

---

## 9. État de cette session (ce qui a été livré)

Mergé et synchronisé sur `develop` :
- **ARM-74** (PR #77) — la liaison (le pont du pivot).
- **ARM-78** (PR #78) — l'espion passif, capturé sur le lab réel par la seule patrouille.
- **ARM-79** (PR #79) — l'archétype éclaireur/soldat, nommé et badgé dans la console.

Preuves visuelles envoyées (captures de la console). Toutes portes vertes à chaque story
(ruff check + format, pytest 214, console eslint + vitest 48 + build) ; historique
trace-clean ; `hygiene` rouge = pied de page seulement (connu, non bloquant).

---

## 10. Les prochaines étapes

1. **Choix du prochain arc** (décision du propriétaire) : Arc B (général humain + IA), Arc C
   (registre + mesures), ou Arc D (fusion de renseignement). Ou d'abord les **finitions
   Arc A** (Caldera classable, archétype dans la flotte hq).
2. Décliner l'arc choisi en stories `ARM-<n>` avec leur ADR, une par branche, test rouge
   d'abord, vérification visuelle sur le réel, squash-merge, puis la suivante.
3. Suites non bloquantes côté propriétaire : désactiver le pied de page d'attribution d'outil
   ajouté aux corps de PR (il n'affecte que le job `hygiene`, pas le merge).

---

## 11. Ressources de référence (à lire / « télécharger »)

Tout est dans le dépôt `youmssi/armee-ia` :

- **Règles & cap** : `AGENTS.md` (et le fichier de règles d'agent associé), `CONTRIBUTING.md`, `ARCHITECTURE.md`,
  `README.md`, `SECURITY.md`, `docs/vision/README.md`, `docs/engineering/principles.md`,
  `docs/engineering/backend.md`.
- **Décisions** : `docs/adr/` (28 ADR + `README.md` l'index).
- **Stories** : `docs/backlog/` (80 fichiers + `README.md` le tableau).
- **Config / vérité unique** : `pyproject.toml` ; le schéma de compétence dans `bench/` ;
  la topologie `lab/shared/topology.json` ; les scénarios `bench/scenarios-real.yaml` ;
  le snapshot `bench/competency.snapshot.json`.
- **Ce document** : `docs/HANDOFF.md`.

Pour reprendre : cloner `youmssi/armee-ia`, lire la section 3, puis la vision (4) et la
roadmap (5), vérifier que les dépendances d'une story sont mergées, et suivre le playbook (8).
