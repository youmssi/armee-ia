# Vision — notes de cap

Ce dossier consigne des intentions de produit décidées avec le propriétaire mais
pas encore planifiées en stories. Ce ne sont pas des engagements de calendrier :
chaque élément deviendra une story `ARM-<n>` quand son tour viendra, avec son ADR.
Le principe de travail reste : **élément par élément, et chaque fois qu'on ajoute
quelque chose qui marche dans la réalité, on le vérifie visuellement** (les messages
reçus sont-ils les bons ? l'effet obtenu est-il bien celui qu'on attendait ?).

## 1. La console visuelle (phase 6, à préciser)

Quand il y aura une vraie partie « utilisateur » (un abonnement réel), le
propriétaire doit **voir son système**, pas seulement lire des rapports :

- une **carte vivante** des nœuds — un peu comme des points dans une galaxie — où
  chaque machine, chaque agent (garde, patrouille, leurre) et leurs liens
  apparaissent ;
- l'**évolution en temps réel** de ce qui se passe : on voit la patrouille veiller,
  puis « on a détecté tel truc, voici son niveau », puis la réponse se déclencher
  (d'abord le repérage, puis les agents qui agissent) ;
- une vue qui **montre réellement** le déroulé d'une attaque et de la défense, pas
  une animation décorative : ce que l'interface affiche doit correspondre aux
  événements réels du terrain.

But : rendre la plus-value **tangible et visible**. C'est l'aboutissement de la
hiérarchie (gardes → colonels → général) une fois `hq` et le général construits.

## 2. La philosophie de notation (à faire évoluer)

Piste retenue à explorer : une note **continue et fine** (par exemple de 0,00 à
1,00, ou l'échelle actuelle /10 affinée) plutôt que binaire, pour pouvoir
**progresser sans plafonner** et distinguer des gains serrés.

- **Plus la note est forte, plus la défense est robuste** : elle élimine davantage
  de faux positifs tout en couvrant un maximum de cas d'attaque réels.
- On garde le garde-fou actuel : une version dont une note recule au-delà de la
  tolérance n'est jamais livrée.

## 3. Les stratégies d'attaque : du simple au complexe, par réutilisation

On construit l'adversaire **progressivement** :

- **commencer par les cas les plus simples et courants** (mot de passe perdu /
  deviné, comptes faibles, etc.) ;
- **monter en difficulté** vers des techniques plus évoluées ;
- **réutiliser** ce qui précède : une stratégie avancée se construit souvent sur
  d'autres. On réutilise leurs étapes, **y compris les messages d'erreur et le
  code**, pour enchaîner : « si telle approche échoue (tel message), on passe à la
  suivante ». L'adversaire devient un arbre de stratégies qui s'appuient les unes
  sur les autres.

Cela rejoint la calibration des seuils et les niveaux d'adversaire (recrue →
vétéran → IA) : chaque palier doit être réellement éprouvé, pas supposé.

## 4. Méthode de travail

- Une story à la fois, sur sa branche, fusionnée dans `develop` (squash).
- **On démarre par le test** quand c'est possible (le test rouge d'abord).
- À chaque brique qui marche sur le terrain **réel**, on l'observe : logs,
  décisions, effet — pour confirmer que le comportement est bien celui attendu.
- Les revues et les fusions sont faites ici, et **aucune trace d'outil d'IA** ne
  doit subsister (commits, titres, descriptions de PR, commentaires, en-têtes).
