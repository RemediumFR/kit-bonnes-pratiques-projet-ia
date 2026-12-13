---
name: corriger-un-bug
description: "À suivre quand on corrige un bug, ou qu'un problème résiste au diagnostic (outil, poste, CI). Reproduire avec des données fictives, écrire le test qui échoue, corriger la cause et toutes ses occurrences, montrer l'avant et l'après."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Corriger un bug

Ce skill complète `preparer-une-modification` : le plan reste à présenter et à faire
valider avant toute modification.

## 1. Reproduire

- Provoquer le bug soi-même, par le même chemin que l'utilisateur (même écran, même
  endpoint), avec des données **fictives** (Faker). Jamais de données réelles, même
  « anonymisées ».
- Si le bug ne se reproduit pas : le dire, puis chercher le déclencheur ou ajouter de
  quoi l'observer. Ne pas corriger à l'aveugle.
- Si l'on ne sait pas depuis quand le problème existe : `git bisect` (voir
  `docs/guide-git.md`, « Retrouver le commit fautif »).

## 2. Écrire le test qui échoue

- Écrire le plus petit test qui met le bug en évidence (skill `ecrire-des-tests`).
- Le lancer : il doit **échouer, pour la bonne raison**.
- Le committer avant la correction, pour que l'historique montre l'échec puis la
  correction.

## 3. Trouver la vraie cause

- Remonter à la décision fautive, pas au symptôme. Pas de rustine du type « si ce cas
  précis, alors contourner ».
- Une hypothèse démentie fait retirer la modification qu'elle avait motivée.
- Après deux échecs reposant sur la même hypothèse, l'écrire et la tester avant
  d'essayer autre chose.

## 4. Corriger

- Corriger la cause une seule fois, au bon endroit (souvent dans `services/`).
- Chercher la même erreur ailleurs dans le code et la corriger partout.
- Relancer le test : il passe. Relancer toute la suite de tests.

## 5. Montrer

Dans la PR :

- le résultat **avant** (l'erreur) et **après** (le bon résultat), tels quels ;
- la cause trouvée, en une ou deux phrases ;
- les autres occurrences corrigées, ou « aucune ».

Si la même erreur s'est déjà produite une fois, proposer un contrôle automatique qui
l'empêche (structure, type, règle ruff ou CI, test).

## 6. Consigner un diagnostic poussé

Avant de diagnostiquer, chercher le symptôme dans `docs/journal-des-problemes.md` :
le problème est peut-être déjà connu.

Si la cause a demandé plusieurs pistes, si une première explication s'est révélée
fausse, ou si la cause reste inconnue : proposer l'entrée du journal (modèle et
critères en tête du document), même pour un problème hors du code (outil, poste,
CI). La règle durable qui en découle va dans le document thématique, qui renvoie à
l'entrée.

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- pstack de Lauren Tan (`cursor/plugins`, licence MIT) : reproduire d'abord, chercher la vraie
  cause, défaire une hypothèse démentie.
- everything-claude-code d'affaan-m (licence MIT) : le test qui échoue avant la correction.
