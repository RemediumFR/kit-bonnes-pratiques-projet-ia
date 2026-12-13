---
name: completer-une-pr-empilee
description: "À suivre quand on ajoute un commit à une PR ouverte sous d'autres PR empilées (correction de relecture, question tranchée, ligne remise à plus tard). Met à jour les PR du dessus par des fusions en cascade, sans réécrire une branche envoyée ni rien pousser sans accord."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Compléter une PR empilée

Règle d'équipe (`docs/guide-git.md`, « PR empilées ») : une correction issue de la
relecture d'une PR va dans cette PR, même si d'autres PR sont empilées au-dessus.
Chaque PR se relit et se valide à deux : elle doit contenir tout son sujet, y
compris ses corrections. Les PR du dessus intègrent ensuite la nouvelle version.

Une branche envoyée ne se réécrit plus (`docs/guide-git.md`, « Mettre à jour une PR
empilée ») : les PR du dessus intègrent leur base par une **fusion**, envoyée
normalement, et non par une repose suivie d'un envoi forcé. Rien n'est réécrit : la
procédure est sûre même si les PR du dessus appartiennent à un autre membre, ou si
quelqu'un met la pile à jour au même moment.

Module « PR empilées ». Le contrôle de la pile (`stack_status.py`, avec
`branch_copies.py` pour les autres branches à récupérer) est rangé dans
le dossier du skill `archiver-les-conversations` (module « conversations et
jetons »), dont il partage la lecture des PR ouvertes et les tests : ce module ne
se copie pas sans ce dossier. Il suppose GitHub et son outil en ligne de commande
(`gh`).

Vocabulaire : la **PR du bas** reçoit le commit ; les **PR du dessus** sont celles
qui visent sa branche, puis celles qui visent ces dernières, jusqu'en haut de la
pile.

Avec le module « mode boosté » : jamais en mode boosté, car une correction de
relecture sort du plan validé. Ce skill garde l'accord habituel, même dans une
conversation où le mode boosté est actif (skill `travailler-en-mode-booste`).

Autre cas, hors de ce skill : une PR à déplacer d'une branche sur une autre, quand
la pile a deux hauts (deux PR ouvertes depuis la même PR). Suivre
`docs/guide-git.md`, « PR empilées », « Remettre en une seule ligne une pile à deux
hauts ».

## 1. Le commit va-t-il dans la PR du bas ?

- **Oui** s'il corrige ou complète son sujet : remarque de sa relecture, question
  qu'elle laissait en suspens, ligne de liste de contrôle issue de sa relecture.
- **Non** s'il ouvre un sujet nouveau (nouvelle PR), ou si la PR du bas est déjà
  fusionnée (nouvelle PR, ou commit dans la PR suivante si elle en dépend).
- **Coût** : une fusion par PR du dessus, envoyée normalement. Si le commit touche
  des fichiers que les PR du dessus modifient beaucoup, chaque fusion risque un
  conflit : le signaler, et proposer de garder le commit plus haut, en le disant
  dans la description de la PR du bas.

## 2. Avant de toucher aux branches

- Arbre de travail propre (`git status`), puis `git fetch`.
- Repérer la pile : `gh pr list --base <branche du bas>`, puis la même commande
  pour chaque branche trouvée, jusqu'à ne plus rien trouver.
- Chaque branche locale de la pile est à jour de GitHub. Une branche absente en
  local : `git switch <branche>` la crée, reliée à la branche du même nom sur
  GitHub. Une branche en retard ou divergente : `stack_status.py --branch
  <branche>` le dit et affiche la commande sûre pour la récupérer (fusion, ou, si
  sa copie a été réécrite, la commande qui ne rejoue que les commits non envoyés).
- Présenter à l'humain : le commit, la PR qui le reçoit, les PR du dessus à mettre à
  jour (et leur auteur), les envois (tous normaux), les descriptions de PR à mettre
  à jour. Attendre son accord.
- Si la PR du bas a un autre auteur que l'humain, il fera `git pull` avant d'y
  retravailler (section 5).

## 3. Ajouter le commit à la PR du bas

- `git switch <branche du bas>`.
- Commit pas encore écrit : l'écrire ici, en suivant les skills habituels
  (`preparer-une-modification`, `ecrire-des-tests`…).
- Commit déjà écrit plus haut dans la pile : `git cherry-pick <commit>`. Un commit
  qui mélange ce sujet et un autre ne se recopie pas tel quel : écrire à part, ici,
  la partie qui revient à la PR du bas.
- Lint, types et tests concernés sur cette branche.
- Avec le module « conversations et jetons » : archive des conversations et
  comptage des jetons **sur cette branche** (skill `archiver-les-conversations`),
  deux commits à part, sous l'accord de l'envoi : la cascade de l'étape 4 les
  porte vers les PR du dessus, et le pilote de fusion des archives règle leur
  fusion. Une branche plus ancienne que la PR qui a déclaré ce pilote les refuse :
  ils se font sur une PR au-dessus de celle-là, et la description de la PR du bas
  le dit par les cases cochées « Archivé — sur la PR #N » et « Jetons — comptés
  sur la PR #N » (skill `preparer-la-pr`, section 6), jamais par une case
  « Reporté » cochée, que le garde-fou des envois refuse.
- `git push` **normal**. S'il est refusé, quelqu'un a poussé entre-temps :
  `git merge --no-edit origin/<branche du bas>`, relancer les tests, puis pousser.
- Mettre à jour sa description (`gh pr edit <n> --body-file <fichier>`) : ce qui
  change, ce qui est touché, le scénario coché avec sa preuve. Si une revue (par
  exemple `/security-review`) n'a été faite que dans une PR du dessus sur ce même
  commit, le dire.

## 4. Mettre à jour les PR du dessus, de bas en haut

Pour chacune, jusqu'au haut de la pile, une fusion de la branche juste en dessous :

1. Noter son dernier commit actuel : `git rev-parse <branche>` (l'« ancienne
   pointe », pour la vérification de l'étape 4).
2. `git switch <branche>`, puis `git merge --no-edit origin/<branche du dessous>`.
   Un commit recopié en dessous (`cherry-pick`) ou un même changement fait des deux
   côtés passe sans conflit.
3. Conflits :
   - documents communs (listes de contrôle, `bienvenue.md`, dates « Dernière mise à
     jour ») : garder les deux apports, sans doublon, puis `git add` et `git merge
     --continue` ;
   - fichiers de jetons ou de conversations : le pilote de fusion des archives
     les fusionne seul, sans conflit (skill `archiver-les-conversations`,
     section 2), à condition que la branche qui reçoit la fusion le déclare :
     Git le lit dans la branche ouverte, pas dans celle qui arrive (essai fait
     dans le projet d'origine). Un conflit sur ces fichiers a donc l'une de trois
     causes :
     - le pilote n'est pas réglé sur le poste : `git merge --abort`, le régler
       (après accord) et relancer la fusion ;
     - la branche du dessus est plus ancienne que la PR qui a déclaré le
       pilote : `git merge --abort`, s'arrêter et demander à l'humain
       (`docs/outils.md`, « Branche d'archivage et moment ») ;
     - deux versions d'une conversation, à la même dernière date, ne comptent
       pas autant de mots masqués : un mot l'est d'un seul côté (le pilote le
       dit). Sans quitter la fusion, relancer l'export de cette conversation
       (skill `archiver-les-conversations`, section 2) ; une conversation d'un
       autre membre : `git merge --abort` et le lui demander.

     Jamais de résolution à la main ;
   - un conflit dans le code d'une PR de l'humain : le résoudre, puis `git add` et
     `git merge --continue` ; s'il n'est pas évident, `git merge --abort` et
     demander ;
   - **un conflit dans le code d'une PR d'un autre membre : `git merge --abort` et
     s'arrêter là.** Les PR plus basses sont déjà à jour et envoyées : rien n'est
     cassé. Proposer à l'humain un commentaire sur cette PR (`gh pr comment`, avec
     son accord) qui dit quelle PR du dessous intégrer et où est le conflit ; son
     auteur fait la suite.
4. Vérifier : `git diff <ancienne pointe> <branche>` ne doit montrer que les
   changements venus d'en dessous. Si le code a changé, relancer lint, types et
   tests (suite complète sur la dernière PR de la pile).
5. `git push` **normal**. Refusé : quelqu'un a poussé entre-temps (souvent l'auteur
   de la PR) ; `git merge --no-edit origin/<branche>`, revérifier, puis pousser.
   Jamais d'envoi forcé.
6. Mettre à jour sa description seulement si quelque chose est parti dans la PR du
   bas (`cherry-pick`) : le retirer, et dire où il est désormais.

## 5. Après

- Vérifier sur GitHub que chaque PR vise toujours la bonne base :
  `gh pr view <n> --json baseRefName`.
- Rappeler à l'humain de prévenir les membres qui ont ces branches sur leur poste :
  `git pull` suffit, sur chaque branche concernée, même avec du travail non envoyé
  (aucun commit n'a été réécrit : pas de doublon). Le dire aussi à l'auteur d'une PR
  où l'on s'est arrêté sur un conflit (étape 4.3). Avec le module « garde-fous de
  Claude Code », le hook de démarrage `stack_guard.py` le leur signale aussi, à
  leur prochaine session : une ligne par branche à récupérer, avec sa commande
  (`docs/guide-git.md`, « Mettre à jour une PR empilée ») ; le message reste
  utile à qui garde une session ouverte. Sans ce module, ils le vérifient
  eux-mêmes : `stack_status.py --other-branches`.
- L'archive et les jetons sont déjà sur la PR du bas (étape 3) : rien à refaire en
  haut de la pile. Avant le pilote de fusion des archives, ils allaient sur la PR
  du haut de la pile, faute de pouvoir les fusionner sans conflit.

## Pièges constatés

- Une nouvelle branche créée depuis `origin/<autre branche>` reste reliée à cette
  autre branche : un `git push` sans argument enverrait le travail sur la PR du
  dessous. Couper le lien dès la création (`git branch --unset-upstream`), puis
  `git push -u origin <branche>` au premier envoi.
- Jamais d'envoi forcé sur une branche envoyée, jamais de réécriture de `main`.
  Seule exception, décidée avec chaque membre concerné : retirer un secret de
  l'historique (`docs/securite.md`).
- La date du jour se vérifie (`date`) avant de l'écrire dans une description ou un
  document, sans la déduire de la conversation : une date fausse a été écrite puis
  corrigée dans le projet d'origine.
- Dans le projet d'origine, des commits ajoutés à une PR du bas n'ont pas été
  reportés sur les PR d'un autre membre posées dessus : les reposer aurait réécrit
  ses commits pendant qu'il reposait lui-même la pile. D'où la règle de la fusion.

## Sources d'inspiration

Aucune source extérieure : procédure tirée du premier déplacement de ce type dans
le projet d'origine (corrections de la relecture structurelle d'une PR, d'abord
écrites dans la PR du dessus), du cas des commits non reportés ci-dessus, et de la
rubrique « PR empilées » de `docs/guide-git.md`.
