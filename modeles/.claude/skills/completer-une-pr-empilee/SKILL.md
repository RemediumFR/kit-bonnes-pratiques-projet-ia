---
name: completer-une-pr-empilee
description: À suivre pour ajouter un commit à une PR ouverte sur laquelle d'autres PR sont empilées (correction issue de sa relecture, question qu'elle laissait en suspens puis tranchée, ligne remise à plus tard), puis reposer les PR du dessus. Garde « 1 PR = 1 sujet » sans écraser ce que d'autres ont poussé. Rien n'est poussé sans accord.
---

# Compléter une PR empilée

Règle d'équipe (`docs/guide-git.md`, « PR empilées ») : une correction issue de la
relecture d'une PR va dans cette PR, même si d'autres PR sont empilées au-dessus.
Chaque PR se relit et se valide à deux : elle doit contenir tout son sujet, y
compris ses corrections. Les PR du dessus sont ensuite reposées sur la nouvelle
version.

Module « PR empilées ». Le contrôle de la pile (`stack_status.py`) est rangé dans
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
- **Coût** : chaque PR du dessus est à reposer. Au-delà de trois PR au-dessus, ou
  si le commit touche des fichiers que les PR du dessus modifient beaucoup, le
  signaler et proposer de garder le commit plus haut, en le disant dans la
  description de la PR du bas.

## 2. Avant de toucher aux branches

- Arbre de travail propre (`git status`), puis `git fetch`.
- Repérer la pile : `gh pr list --base <branche du bas>`, puis la même commande
  pour chaque branche trouvée, jusqu'à ne plus rien trouver.
- Chaque branche locale de la pile est identique à GitHub (`git rev-parse` de la
  branche et de `origin/<branche>`). Une branche absente en local : `git switch
  <branche>` la crée, reliée à la branche du même nom sur GitHub. Une branche en
  retard : la mettre à jour d'abord. Une branche qui a divergé : s'arrêter et
  demander.
- Présenter à l'humain : le commit, la PR qui le reçoit, les PR à reposer, les
  envois (normal pour la PR du bas, forcé sécurisé pour les autres), les
  descriptions de PR à mettre à jour. Attendre son accord : un envoi forcé réécrit
  l'historique des PR du dessus.
- Si la PR du bas a un autre auteur que l'humain, il devra récupérer la nouvelle
  version avant d'y retravailler (étape 5).

## 3. Ajouter le commit à la PR du bas

- `git switch <branche du bas>`.
- Commit pas encore écrit : l'écrire ici, en suivant les skills habituels
  (`preparer-une-modification`, `ecrire-des-tests`…).
- Commit déjà écrit plus haut dans la pile : `git cherry-pick <commit>`. Un commit
  qui mélange ce sujet et un autre ne se recopie pas tel quel : écrire à part, ici,
  la partie qui revient à la PR du bas.
- Lint, types et tests concernés sur cette branche.
- `git push` **normal** : la branche ne fait que s'allonger. S'il est refusé,
  quelqu'un a poussé entre-temps : `git pull --rebase`, relancer les tests, puis
  pousser.
- Mettre à jour sa description (`gh pr edit <n> --body-file <fichier>`) : ce qui
  change, ce qui est touché, le scénario coché avec sa preuve. Si une revue (par
  exemple `/security-review`) n'a été faite que dans une PR du dessus sur ce même
  commit, le dire.

## 4. Reposer les PR du dessus, de bas en haut

Pour chacune, sur la branche juste en dessous :

1. Noter son dernier commit actuel : `git rev-parse <branche>` (l'« ancienne
   pointe »).
2. Ne rejouer que les commits propres à cette PR :
   `git rebase --onto <branche du dessous> <ancienne pointe de la branche du dessous> <branche>`.
   - Pour la première PR au-dessus de la PR du bas, l'ancienne pointe de la
     branche du dessous est celle de la PR du bas avant le nouveau commit ;
     pour les suivantes, celle notée à l'étape 1 pour la PR juste en dessous.
   - Pourquoi `--onto` : un simple `git rebase <branche du dessous>` rejoue
     aussi les commits de la PR du dessous. Git saute ceux qui sont restés
     identiques, mais pas ceux réécrits pendant une résolution de conflit,
     d'où un faux conflit (constaté dans le projet d'origine, après la
     résolution d'un conflit dans la PR du dessous : `git rebase --abort`,
     puis `--onto`, sans conflit).
   - Un commit recopié en dessous (`cherry-pick`) est sauté de lui-même
     (« skipped previously applied commit ») ; un même changement fait des deux
     côtés passe sans conflit.
3. Conflits :
   - documents communs (listes de contrôle, `bienvenue.md`, dates « Dernière mise à
     jour ») : garder les deux apports, sans doublon ;
   - fichiers de jetons ou de conversations : ne pas résoudre à la main ; relancer
     le comptage ou l'export (skill `archiver-les-conversations`) ;
   - un commit devenu vide : `git rebase --skip` ;
   - un conflit dans le code : le résoudre, puis `git add` et `git rebase
     --continue` ; s'il n'est pas évident, `git rebase --abort` et demander.
4. Vérifier : `git diff <ancienne pointe> <branche>`. Vide : le contenu est
   identique à celui déjà testé, les résultats précédents valent toujours (le dire
   dans la description). Sinon : relancer lint, types et tests (suite complète sur
   la dernière PR de la pile).
5. `git push --force-with-lease=<branche>:<ancienne pointe> origin <branche>`.
   L'ancienne pointe écrite en toutes lettres protège même après un `git fetch`.
   Refusé (« stale ») : quelqu'un a poussé entre-temps ; s'arrêter et demander,
   jamais forcer autrement.
6. Mettre à jour sa description : retirer ce qui est parti dans la PR du bas, dire
   que la PR a été reposée. Un message de commit qui cite ce qui est parti ne se
   réécrit pas ici (il faudrait un rebase interactif) : le signaler, il se corrige
   au « Squash and merge ».

## 5. Après

- Vérifier sur GitHub que chaque PR vise toujours la bonne base et contient les
  bons commits : `gh pr view <n> --json baseRefName,commits`.
- Rappeler à l'humain de prévenir les membres qui ont ces branches sur leur poste.
  Pour la PR du bas, `git pull` suffit (elle s'est seulement allongée). Pour une PR
  reposée : `git fetch`, puis `git switch <branche>` et `git reset --hard
  origin/<branche>`, seulement s'ils n'ont rien de non envoyé dessus ; jamais
  `git pull`, qui mélangerait l'ancien et le nouvel historique (commits en double).
- À la fin, sous l'accord de l'envoi (comme `preparer-la-pr`, section 6) :
  archiver la conversation et compter les jetons (skill
  `archiver-les-conversations`, module « conversations et jetons »), deux commits à part sur la **PR du haut de la
  pile**, envoi normal ; ainsi aucune autre PR n'est à reposer. Avant, sur cette
  branche, le contrôle de la pile (`stack_status.py`, skill `preparer-la-pr`,
  section 6) doit répondre 0 : il confirme que c'est bien le haut et qu'elle est à
  jour. Le contrôle des autres PR (skill `archiver-les-conversations`, section 2)
  refuse une branche à laquelle manquent des archives d'une autre PR.

## Pièges constatés

- Une nouvelle branche créée depuis `origin/<autre branche>` reste reliée à cette
  autre branche : un `git push` sans argument enverrait le travail sur la PR du
  dessous. Couper le lien dès la création (`git branch --unset-upstream`), puis
  `git push -u origin <branche>` au premier envoi.
- Jamais `git push --force` seul, jamais de réécriture de `main`.
- La date du jour se vérifie (`date`) avant de l'écrire dans une description ou un
  document, sans la déduire de la conversation : une date fausse a été écrite puis
  corrigée dans le projet d'origine.

## Sources d'inspiration

Aucune source extérieure : procédure tirée du premier déplacement de ce type dans
le projet d'origine (corrections de la relecture structurelle d'une PR, d'abord
écrites dans la PR du dessus), et de la rubrique « PR empilées » de
`docs/guide-git.md`.
