# Plan du projet et décisions

Document d'accueil de l'équipe : le projet, ses grandes décisions et la feuille de
route. Il complète `CLAUDE.md`, qui fixe les règles de code. L'index de tous les
documents est dans `docs/index-des-documents.md`.

À mettre à jour quand le projet, le positionnement ou les modules changent, et pour
tenir à jour le statut des étapes de la feuille de route. Les décisions de détail
vont dans le document thématique que désigne l'index (colonne « Quand le mettre à
jour ») : voir `CLAUDE.md`, « Documentation du projet ».
Dernière mise à jour : JJ/MM/AAAA.

## 1. Le projet

<à adapter : nom du projet, ce qu'il fait, pour qui, objectif ; d'où il part
(logiciel existant, maquette…).>

### Équipe

| Membre | Rôle | Apport au projet | À solliciter pour |
|---|---|---|---|
| <à adapter : prénom> | <rôle> | <ce que la personne a apporté> | <sujets> |

Ce tableau ne contient que ce qui sert à toute l'équipe (rôles, qui solliciter).
Le niveau et les préférences de chacun avec Claude Code restent dans la mémoire de
Claude, sur le poste de la personne (skill `accueillir-un-membre`).

## 2. Positionnement et modules

### Positionnement

| Décision | Statut |
|---|---|
| <à adapter : ligne rouge produit, inscrite aussi dans `CLAUDE.md`> | Décidé |

### Modules

| Module | Contenu | Référence |
|---|---|---|
| <à adapter> | | |

Chaque module est développé en « tranche fine » complète (base de données → écran).

## 3. Feuille de route

Chaque étape a sa liste de contrôle dans `docs/listes-de-controle.md`. Une étape n'est
terminée que lorsque sa liste est cochée, dans une PR `docs: clôture de l'étape ...` ;
une case non cochée est traitée ou explicitement repoussée, avec sa raison.

| Étape | Contenu | Statut |
|---|---|---|
| Mise en place | Structure du dépôt, `CLAUDE.md`, skills, docker-compose, hooks pre-commit, modèle de pull request, plan et décisions | À faire |
| 1. Préalables | CI, initialisation du backend, socle commun (utilisateurs, rôles, isolation des données) | À faire |
| <à adapter : étapes fonctionnelles> | | |
| MVP stress-testé | Le prototype complet mis à l'épreuve avant d'être montré à l'extérieur : charge, cas limites, sécurité, reprise après incident, ménage des raccourcis | À faire |

Phases suivantes : pré-commercialisation, pilote, déploiement, puis éventuellement
application de bureau. Ce qui doit être prêt à chaque phase est dans
`docs/listes-de-controle.md`.

## 4. Règles non négociables

- Aucune donnée réelle dans le dépôt, sur les postes ou dans une conversation avec
  une IA. Données de test fictives uniquement.
- Aucun secret dans le dépôt, y compris dans les fichiers d'exemple (`.env.example`).
- Ne jamais connecter un agent IA à une base de production.
- Dans le prototype : services extérieurs en mode test (sandbox), emails captés par
  un faux serveur de messagerie local.

## Documents du projet

L'index de tous les documents, avec le moment où lire chacun : `docs/index-des-documents.md`
(importé par `CLAUDE.md`).
