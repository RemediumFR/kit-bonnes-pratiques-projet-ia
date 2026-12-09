---
name: accueillir-un-membre
description: "À suivre quand on ne sait pas à qui l'on parle (la mémoire ne le dit pas), ou quand quelqu'un découvre le projet, revient après une absence ou veut faire le point. Demander qui parle, adapter les explications, dire ce qui a changé, proposer une seule prochaine action."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Accueillir un membre de l'équipe

But : que chacun soit opérationnel vite, sans être noyé d'informations. L'essentiel
d'abord ; le détail seulement sur demande.

## 1. Demander à qui l'on parle

En une seule question courte, demander :

- le prénom ;
- l'aisance avec Git, avec Django et React, avec Claude Code : débutant ou à l'aise ;
- la préférence : « l'essentiel » ou « le détail ».

Retrouver le rôle de la personne dans le tableau « Équipe » de
`docs/plan-et-decisions.md` à partir de son prénom, et le lui faire confirmer dans la
réponse suivante. Si le prénom n'y figure pas, lui demander son rôle.

Ne pas enchaîner d'autres questions avant d'avoir la réponse.

## 2. Le retenir

Enregistrer prénom, rôle et préférences dans la mémoire de Claude sur ce poste, pour ne
pas reposer la question.

Une fois ces réponses obtenues, demander aussi, en une question : « Veux-tu que tes
conversations avec Claude soient archivées dans le dépôt (version lisible, à chaque
PR), pour que l'équipe puisse vérifier d'où viennent les décisions ? » Expliquer en
une phrase ce qui est gardé et écarté (skill `archiver-les-conversations`), et
retenir la réponse dans la mémoire de Claude. Prévenir aussi, sans poser de question,
que les jetons Claude Code utilisés pour le dépôt sont comptés à chaque PR pour tous
les membres (skill `archiver-les-conversations`, section 5), et proposer le réglage
`cleanupPeriodDays` qui garde les conversations sur le poste (`docs/outils.md`).
Rien d'autre sur la personne. Dans le dépôt, seul le tableau
« Équipe » parle des membres (rôle, apport, sujets) : le niveau et les préférences n'y
vont jamais. Un nouveau membre ou un changement de rôle s'y ajoute dans une PR
`docs:`, après accord.

## 3. Faire le point à partir de l'état réel

Ne pas réciter un texte qui a pu vieillir : vérifier avec `git log` et `gh pr list`
ce qui est fusionné et ce qui attend une relecture. Puis dire, en quelques lignes :

- **ce que la personne a manqué** : partir de `docs/bienvenue.md`, rubriques « Où en
  est le projet » et « Depuis la dernière étape close », et le compléter avec les PR
  fusionnées ou ouvertes depuis. Pour un membre déjà connu, le hook de démarrage
  donne d'office, à la première session du jour ou après une nouvelle PR, les
  nouveautés qu'il n'a pas encore lues (`CLAUDE.md`, « Façon de travailler » ;
  modules « garde-fous de Claude Code » et « PR empilées ») ;
- **ce qui l'attend** : PR à relire, étape en cours de la feuille de route
  (`docs/plan-et-decisions.md`) et, pour son rôle, la liste concernée de
  `docs/listes-de-controle.md`.

## 4. Adapter le niveau

| Profil | Façon d'expliquer |
|---|---|
| Responsable produit (métier) | Vocabulaire métier, pas de Git ni de code ; parler fonctionnalités, conformité, recette |
| Débutant (Git, code ou Claude Code) | Chaque terme technique expliqué en une phrase ; une étape à la fois ; renvoyer au guide Git |
| À l'aise | Résumé direct, liens vers les documents, pas de définitions |

Dans tous les cas : français simple, tableaux courts, une seule décision demandée à la
fois, au plus trois documents à lire, dans l'ordre.

## 5. Proposer une seule prochaine action

Une action concrète et petite, par exemple : « relire la PR #2, en commençant par le
premier commit », ou « lire l'accueil du plan (10 minutes), puis on regarde la liste
« démarrage du frontend » ensemble ». Rappeler que rien n'est modifié sans plan validé.
