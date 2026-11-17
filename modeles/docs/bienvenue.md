# Bienvenue sur <à adapter : nom du projet>

Une page pour rattraper le fil en cinq minutes. Le détail est dans les documents cités ;
inutile de tout lire d'un coup.

Dernière mise à jour : JJ/MM/AAAA. Tenue à jour dans chaque PR importante (skill
`preparer-la-pr`) : elle décrit l'état du projet une fois cette PR fusionnée.

<!--
Mode d'emploi de la mise à jour (invisible à l'affichage) :
- Qui : la PR elle-même, si elle est importante (crée un module, refond une partie,
  modifie plus d'environ 300 lignes hors tests et migrations) ou change ce qu'un
  nouvel arrivant doit savoir. Les changements n'arrivent dans main qu'à la fusion.
- « Ce qui a déjà été validé » : une entrée par PR, « **PR #N « Titre court »** »
  et sa place dans la feuille de route, puis trois à cinq puces sans détail
  technique : ce que la personne peut désormais faire, savoir ou doit respecter,
  avec le document où trouver le détail. Terminer, s'il y a lieu, par
  « **à faire après avoir récupéré le code** » (nouvelle variable, migration…).
- « Ce qui t'attend » : l'étape en cours et ce qui y reste ; les PR à relire et la
  façon de les fusionner si elle change (PR empilées, par exemple).
- « Par où commencer » : seulement si les documents d'entrée changent (trois au
  plus, dans l'ordre).
- Mettre à jour la date « Dernière mise à jour ». Rester sous cinq minutes de
  lecture : le détail va dans les documents thématiques, pas ici.
-->


## Le projet en trois phrases

<à adapter : ce que fait le logiciel, pour qui, et la ligne rouge produit. Le code
est écrit en grande partie avec Claude Code, encadré par des règles que Claude lit
lui-même (`CLAUDE.md`).>

## Ce qui a déjà été validé

Rien pour l'instant.

## Ce qui t'attend

- **L'étape en cours de la feuille de route** (`docs/plan-et-decisions.md`) : lire
  d'abord sa liste de contrôle (`docs/listes-de-controle.md`).
- **Les PR qui attendent ta relecture** : demande à Claude « fais-moi le point », il
  les vérifie sur GitHub. Attendre que la CI soit verte avant de relire. Pour
  fusionner une PR : choisir **« Squash and merge »** (pas l'option par défaut).

## Par où commencer

1. `docs/plan-et-decisions.md` : le projet, la feuille de route, l'index des documents.
2. `docs/guide-git.md` : comment on travaille, de la branche à la fusion.
3. `docs/guide-prompting.md` : comment rédiger une demande à Claude Code.

## Besoin d'aide

Demander à Claude Code : « Je me replonge dans le projet, fais-moi le point ». Il
commencera par te demander qui tu es, puis adaptera ses explications.
