# Plan du projet et décisions

Document d'accueil de l'équipe : le projet, ses grandes décisions, la feuille de
route, et l'index des autres documents (en fin de document). Il complète `CLAUDE.md`,
qui fixe les règles de code.

À mettre à jour quand le projet, le positionnement, les modules ou l'index changent,
et pour tenir à jour le statut des étapes de la feuille de route. Les décisions de
détail vont dans le document thématique que désigne l'index (colonne « Quand le
mettre à jour ») : voir `CLAUDE.md`, « Documentation du projet ».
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

| Document | Contenu | Quand le lire | Quand le mettre à jour |
|---|---|---|---|
| `docs/bienvenue.md` | le projet en bref, ce qui a été validé, ce qui attend | en premier, en arrivant sur le projet ou après une absence | dans chaque PR importante ou qui change ce qu'un arrivant doit savoir (mode d'emploi en tête du document) |
| `docs/decisions-produit.md` | décisions de détail, utilisateurs et rôles, connexion et comptes | avant de travailler sur une fonctionnalité | à chaque décision sur une fonctionnalité, les rôles, la connexion ou les comptes |
| `docs/architecture.md` | architecture, stack, principes de données, décisions de mise en œuvre | avant de toucher à la structure ou aux données | à chaque décision de structure, de stack, de données ou de mise en œuvre (contexte, décision, conséquences, date) |
| `docs/outils.md` | environnement de travail, CI et ses limites connues, évaluation des outils, outils retenus et écartés | avant de configurer l'environnement, de proposer un outil ou une dépendance ; quand la CI échoue | à chaque outil ou dépendance évalué, changement de la CI ou de l'environnement, nouvelle limite de la CI constatée |
| `docs/questions-ouvertes.md` | questions en attente de décision | avant de prendre une décision | quand une question apparaît ; la retirer une fois tranchée, sa décision allant dans le document concerné |
| `docs/conformite.md` | obligations légales et réglementaires | avant toute fonctionnalité qui collecte, conserve ou transmet des données personnelles ; avant tout engagement avec un client | à chaque obligation identifiée, couverte ou close |
| `docs/securite.md` | mesures techniques de sécurité, risques connus, incidents, conduite à tenir | avant de toucher une zone sensible (la liste qui impose `/security-review` dans `CLAUDE.md`) ; **tout de suite** en cas d'incident | à chaque mesure décidée ou mise en place, risque identifié, incident ouvert ou clos |
| `docs/journal-des-problemes.md` | problèmes techniques dont la cause a demandé un diagnostic poussé | quand un problème résiste, avant de le diagnostiquer | à la fin d'un diagnostic poussé, résolu ou non (critères en tête du document) |
| `docs/guide-git.md` | procédure Git de l'équipe, dont les PR empilées | au besoin | quand la procédure Git de l'équipe change |
| `docs/guide-prompting.md` | comment rédiger une demande à Claude Code (et comment Claude Code confie une tâche) | avant de rédiger une demande ou de confier une tâche | quand la méthode de demande change |
| `docs/listes-de-controle.md` | ce qui doit être vrai à chaque étape, et ce qui y est remis | au début de chaque étape et avant de la déclarer terminée | quand une exigence ou une tâche remise à plus tard apparaît ; cases cochées seulement dans la PR de clôture de l'étape |
| `docs/consommation-ia/` | jetons Claude Code de chaque membre, tarifs datés | pour suivre la consommation de l'équipe | à chaque PR (skill `archiver-les-conversations`, section 5) |
| `docs/archives/` | documents historiques, non normatifs | jamais comme référence | jamais : documents figés |
| `docs/archives/conversations/` | conversations avec Claude Code, en version lisible : la source des décisions et des documents | jamais comme référence ; à la demande d'un membre, pour vérifier l'origine d'une décision (Claude demande l'autorisation avant chaque lecture) | à chaque PR, pour les membres qui l'ont choisi (skill `archiver-les-conversations`) ; un nouvel export remplace le précédent |
