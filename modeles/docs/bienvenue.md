# Bienvenue sur <à adapter : nom du projet>

Une page pour rattraper le fil en cinq minutes : où en est le projet, ce que tu as
peut-être manqué, ce qui t'attend. Le détail est dans les PR (liens `#N`, sur GitHub)
et dans les documents cités ; inutile de tout lire d'un coup.

Dernière mise à jour : JJ/MM/AAAA. Elle décrit l'état du projet une fois fusionnées
les PR qu'elle cite.

<!--
Mode d'emploi de la mise à jour (invisible à l'affichage) :
- Qui : la PR elle-même, si elle est importante (crée un module, refond une partie,
  modifie plus d'environ 300 lignes hors tests et migrations) ou change ce qu'un
  nouvel arrivant doit savoir.
- Quand : à l'ouverture de la PR, avec son vrai numéro, sous l'accord de l'envoi
  (skill preparer-la-pr, section 6). Le texte est préparé avant et présenté avec la
  description.
- Quoi : deux ajouts, jamais de récit (le détail est dans la PR et dans les
  documents thématiques) :
  - le lien vers la PR sur la ligne de son étape, ou de l'outillage, dans « Où en
    est le projet » ;
  - une ligne en haut de « Depuis la dernière étape close » : date, lien, ce que la
    personne peut désormais faire, savoir ou doit respecter (dont ce qu'il faut
    faire après avoir récupéré le code), et le document où trouver le détail.
  Ajuster au besoin « Ce qui t'attend ».
- Quand une étape se clôt : la PR de clôture résume la ligne de l'étape dans « Où en
  est le projet » (dates, liens vers toutes ses PR, liste de contrôle), et vide
  « Depuis la dernière étape close » : chaque PR y est déjà citée sur sa ligne. Une
  consigne encore à faire passe dans « Ce qui t'attend ».
- Longueur : environ 1 000 mots affichés au plus, hors ce mode d'emploi et les
  adresses des liens (cinq minutes de lecture). Au-delà, la PR qui dépasse regroupe
  les plus anciennes lignes de « Depuis la dernière étape close » par sujet, en une
  ligne de liens chacune.
- Mettre à jour la date « Dernière mise à jour ».
-->

## Le projet en trois phrases

<à adapter : ce que fait le logiciel, pour qui, et la ligne rouge produit. Le code
est écrit en grande partie avec Claude Code, encadré par des règles que Claude lit
lui-même (`CLAUDE.md`).>

## Où en est le projet

Le statut détaillé des étapes est dans la feuille de route
(`docs/plan-et-decisions.md`, section 3). Une ligne par étape, avec les liens vers
ses PR :

- **Mise en place** (à faire) : structure du dépôt, règles, plan.
- <à adapter : une ligne par étape, au format « **Étape N, sujet** (statut) : ce
  qu'elle contient en une phrase — [#N](adresse de la PR), [#N](adresse) ».>

## Depuis la dernière étape close

La plus récente en haut. Pour tout ce qui précède : « Où en est le projet ».

Rien pour l'instant. Format d'une ligne :
« JJ/MM — [#N](adresse de la PR) : ce qui change pour toi, en une phrase (document
où trouver le détail). »

## Ce qui t'attend

- **L'étape en cours de la feuille de route** (`docs/plan-et-decisions.md`) : lire
  d'abord sa liste de contrôle (`docs/listes-de-controle.md`).
- **Après avoir récupéré le code** : comparer ton `.env` à `.env.example`, lancer
  les migrations et relire le `README`.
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
