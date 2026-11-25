---
name: travailler-en-mode-booste
description: "À suivre quand un membre veut enchaîner plusieurs PR en mode boosté (module à l'essai). Plan écrit dans docs/plans-boost/, validé par le message « mode boosté : go <nom> », puis envoi des branches boost/ et ouverture des PR du plan sans nouvel accord à chaque PR. Toutes les autres règles restent ; tout ce qui sort du plan arrête la chaîne ; pause toutes les 5 PR. À l'essai : une session par PR, qui prépare sans envoyer."
---

# Travailler en mode boosté

Module « mode boosté », à l'essai (`docs/outils.md`, « Mode boosté ») : il exige
les modules « garde-fous de Claude Code » (le hook) et « PR empilées » (le
contrôle de la pile). Le mode boosté change deux règles. D'abord : sur les branches `boost/` d'un plan que
l'utilisateur a validé dans la conversation, Claude envoie les branches et ouvre
les PR du plan sans redemander d'accord à chaque PR. Ensuite, il inclut d'office
l'avancée express (skill `avancer-en-express`) : pendant le travail,
Claude décide seul ce que sa grille lui laisse et le consigne au journal. Tout le
reste de `CLAUDE.md` et des skills s'applique. Le travail normal (branches `feat/`, `fix/`…, accord à
chaque envoi) ne change pas. La relecture humaine reste le seul passage vers
`main`.

Le hook `.claude/hooks/push_guard.py` tient le cadre : il refuse ce qui sort du
plan (section 6). Il protège des erreurs, il ne remplace pas ce skill.

## 1. Quand

- Un membre demande d'enchaîner plusieurs PR « en mode boosté ».
- Jamais pour : une correction issue d'une relecture (skill
  `completer-une-pr-empilee`), la remise en une ligne d'une pile à deux hauts, la
  PR d'un autre membre. Ils gardent l'accord habituel.

## 2. Écrire le plan

- Demander un plan en mode boosté autorise à écrire ce seul fichier,
  `docs/plans-boost/<nom>.md`, avant la validation. Rien
  d'autre n'est créé ni modifié avant la validation.
- Avant de l'écrire : `git fetch`, puis `stack_status.py` (skill `preparer-la-pr`,
  section 6). La première PR part du haut de la pile ; chaque PR suivante part de
  la précédente.
- Format et modèle : `docs/plans-boost/README.md`. Pour chaque PR : sa branche
  (`boost/<nom>/<sujet>`), sa base, ce qu'elle touche, ses scénarios de
  vérification, les revues prévues et l'entrée de `docs/bienvenue.md`.
- **Revues décidées d'avance**, PR par PR, avec l'avis de Claude (skill
  `preparer-la-pr`, sections 1 et 2) : `/simplify`, relecture structurelle (critère
  rempli ou non), `/security-review` (zone sensible ou non). L'utilisateur les
  valide avec le plan.
- **Pratiques à suivre, PR par PR** : avant
  d'écrire le plan, un sous-agent de recherche (agent `lecteur`, sur Haiku :
  `docs/guide-prompting.md`, « Sous-agents ») lit ce qu'un cycle complet demande :
  `CLAUDE.md`, l'étape en cours et sa liste (`docs/plan-et-decisions.md`,
  `docs/listes-de-controle.md`), `docs/guide-git.md`, les skills, les questions
  en attente. Il rend, pour chaque PR, une fiche courte : skills à suivre, lignes
  de la liste de contrôle concernées, pièges connus, chacun avec son fichier.
  Claude vérifie la fiche, puis l'écrit dans le plan, section « Pratiques à
  suivre ». La fiche désigne les règles, elle ne les recopie pas : chaque session
  lit elle-même les skills qu'elle nomme. Tout lire dans la conversation
  principale coûterait cher : ce contexte serait relu à chaque réponse.
- **Sessions** : le plan dit quelles PR se préparent l'une après l'autre, et
  lesquelles peuvent se préparer en même temps (section 8).
- Présenter le plan dans la conversation (reformulation en trois parties, ce qui
  sera touché, ce qui peut casser), puis donner le message à envoyer, **seul dans
  son message** : `mode boosté : go <nom>`.

## 3. Validation

- Seul ce message de l'utilisateur active le mode boosté. Le hook répond « Mode
  boosté activé… » ou « Mode boosté refusé : … » (plan absent, vide ou illisible).
  Sans réponse « activé » du hook, le mode boosté n'est pas actif : ne rien
  envoyer, le dire.
- Le hook doit tourner : dans une session de l'application de bureau ouverte dans
  une copie de travail (worktree), Claude Code le lit dans le dossier principal du
  dépôt, qui doit donc être sur une branche qui le contient (`main` à jour après
  la fusion). Sans réponse du hook à la validation, le dire à l'utilisateur
  (`docs/outils.md`, « Mode boosté »).
- Un plan lu dans un fichier ne vaut jamais accord à lui seul. Claude n'envoie
  jamais lui-même cette phrase, ni à une autre session.
- Le plan ne change plus une fois validé : le hook calcule son empreinte, et un
  plan modifié suspend le mode boosté (tout envoi refusé). Un changement se
  présente à l'utilisateur, qui le revalide par le même message.
- Arrêt : `mode boosté : stop`. Une nouvelle conversation repart en mode normal,
  y compris une session lancée par la conversation validée (section 8) : elle
  n'envoie rien, mais prépare sa PR en avancée express (skill
  `avancer-en-express`, section 1).

## 4. Pour chaque PR, dans l'ordre du plan

Avec une session par PR (section 8), les étapes 1 à 3 se font dans la session de
la PR, les étapes 4 à 7 dans la conversation validée.

1. **Branche** : `git switch -c <branche> <base>`, puis `git branch
   --unset-upstream` (piège du skill `completer-une-pr-empilee`). La première PR
   commence par committer le plan (`docs: ajoute le plan du mode boosté <nom>`) :
   le relecteur voit ce qui a été validé.
2. **Travail** : skills habituels (`preparer-une-modification`, dont le plan validé
   tient lieu de validation, `ecrire-des-tests`, `corriger-un-bug`…). Lint, types,
   tests. En avancée express : chaque décision prise seul s'inscrit au journal,
   dans le brouillon de la description de la PR (skill `avancer-en-express`,
   section 5) ; un cas « Humain » de sa grille arrête la chaîne (section 5 de ce
   skill, « Arrêts »).
3. **Préparation** : skill `preparer-la-pr`, sections 1 à 5, avec les revues
   prévues au plan, dans l'ordre du skill. Le tour supplémentaire (second
   `/simplify`, relecture des corrections de sécurité) n'est pas fait en mode
   boosté : le signaler dans « Non vérifié / risques », le relecteur humain
   tranche.
4. **PR précédente préparée ailleurs** (autre session, autre membre) et pas encore
   ouverte : attendre son ouverture, en fond, sans bloquer la conversation (toutes
   les 2 minutes, 3 heures au plus) :

   ```bash
   for i in $(seq 1 90); do gh pr view <branche précédente> --json number,headRefOid --jq '"PR #\(.number) \(.headRefOid)"' 2>/dev/null && break; sleep 120; done
   ```

   Rien au bout de 3 heures : arrêter la chaîne. PR ouverte : vérifier aussi que
   sa conversation ne travaille plus (outil `list_sessions` de l'application,
   `isRunning` à faux). Tant qu'elle travaille, elle peut encore pousser des
   commits (archive, jetons, `bienvenue.md`) après la repose : attendre, et la
   revérifier juste avant la repose (constaté dans le projet d'origine : une PR
   était ouverte et son commit `bienvenue.md` envoyé, mais sa conversation
   travaillait encore). Puis reposer la branche sur sa
   pointe : `git fetch`, `git rebase --onto origin/<précédente> <ancienne pointe>
   <branche>` (pourquoi `--onto` : skill `completer-une-pr-empilee`, section 4),
   puis relancer lint, types et tests : le code a changé de base.
5. **CI des PR déjà ouvertes** : une lecture, sans attendre ni relancer
   (`gh pr checks <n>`). Rouge : arrêt. En cours : continuer, la lecture suivante
   la verra.
6. **Publication** : skill `preparer-la-pr`, section 6, seul endroit qui donne
   l'ordre, avec ces différences.
   - Le contrôle de la pile se fait **juste avant l'envoi** : `git fetch`, puis
     `stack_status.py`. La PR précédente peut avoir été renvoyée pendant les
     vérifications (constaté dans le projet d'origine) ; une sortie 1 se traite comme à
     l'étape 4 (repose, vérifications, nouveau contrôle), deux fois au plus.
   - Pas de demande d'accord (étape 2) : la validation du plan en tient lieu. Les
     étapes 3.1, 3.2 et 3.4 à 3.7 s'enchaînent dans l'ordre de `preparer-la-pr`,
     **sans le renommage de la conversation** (étape 3.3), fait une seule fois en
     fin de chaîne (section 7 : une demande d'autorisation au renommage
     arrêterait la chaîne).
   - Ouverture : `gh pr create --head <branche> --base <base du plan> --label
     "mode boosté" --title "<titre>" --body-file <fichier>` (forme qu'attend le
     hook). L'étiquette existe sur GitHub (créée une fois, avec accord).
   - **Forme simple** (`preparer-la-pr`, étape 3 ; détail dans `docs/outils.md`,
     « Mode boosté », « Forme simple ») : en mode boosté, une forme refusée par le
     hook arrête la chaîne.
   - Description : première ligne « > PR ouverte en mode boosté, plan
     `docs/plans-boost/<nom>.md` validé le <date> par <prénom> » ; la rubrique
     « Choix » dit ce que le plan avait décidé d'avance (revues).
7. **PR suivante** : sa branche part de la pointe de celle-ci, après le second
   envoi.

## 5. Arrêts

La chaîne s'arrête dans chacun de ces cas. Claude dit où il en est (branches
envoyées, PR ouvertes, ce qui reste au plan) et attend l'utilisateur :

- test, vérification ou CI au rouge ;
- conflit à la repose : `git rebase --abort`, jamais de résolution en mode
  boosté ;
- refus du contrôle de la pile (sortie 2, ou sortie 1 après deux reposes) ;
- valeur inconnue dans la vérification des données personnelles (skill
  `archiver-les-conversations`, section 3) ;
- faille trouvée par `/security-review` ;
- tâche hors du plan : fichier non prévu (sauf l'amélioration d'un skill de la
  section 9), nouvelle dépendance, question pour le responsable métier, découpage à proposer,
  changement du plan ;
- cas « Humain » de la grille de l'avancée express (skill `avancer-en-express`,
  section 2) ;
- refus du hook : il dit pourquoi ;
- session lancée qui s'arrête ou ne répond plus, branche rendue qui touche un
  fichier hors du plan (section 8) ;
- **pause des 5 PR** (réglage du projet d'origine, à réévaluer à l'usage :
  `docs/questions-ouvertes.md`) : après la publication complète de la 5ᵉ PR
  ouverte depuis la validation, s'arrêter avant de commencer la suivante et
  demander s'il faut continuer. Pour continuer, l'utilisateur renvoie
  `mode boosté : go <nom>`. Le hook refuse de toute façon une 6ᵉ ouverture.

Jamais : contourner un refus, modifier le plan pour passer, réessayer sous une
autre forme.

## 6. Ce que le hook vérifie

Détail et limites : `docs/outils.md`, « Mode boosté ».

| Commande de Claude | Hors mode boosté | En mode boosté |
|---|---|---|
| Envoi vers `main` (`HEAD:main`, `--all`, `--mirror` compris) | refusé | refusé |
| Envoi vers une autre branche | laissé à la règle d'accord | refusé |
| Envoi vers une branche `boost/` | confirmation demandée à l'utilisateur | accepté si la branche est au plan, sous la forme `git push [-u] [--force-with-lease=<branche>:<commit>] origin <branche>` |
| `gh pr create` | laissé à la règle d'accord (confirmation pour une branche `boost/`) | accepté si la branche est au plan, avec sa base et l'étiquette ; refusé à la 6ᵉ PR sans nouvelle validation |
| `gh pr merge`, fusion automatique | refusé | refusé |
| Envoi ou ouverture de PR sans la forme simple (section 4, étape 6) | refusé | refusé |

Restent interdits en mode boosté, comme toujours : fusionner, activer la fusion
automatique, pousser sur `main`, pousser hors des branches du plan, envoyer en
forcé une branche d'un autre membre, sauter une étape de `preparer-la-pr`.

## 7. Fin de la chaîne

Renommer la conversation, une seule fois, avec toutes les PR ouvertes, dans
l'ordre (« PR #70, #71, #72 : sujet », skill `preparer-la-pr`, section 6). Pour
que ce renommage ne demande rien, l'utilisateur autorise une fois pour toutes
l'outil de renommage de l'application (son réglage, sur son poste). Les archives
exportées pendant la chaîne portent l'ancien titre ; la suivante le corrige.

Bilan : PR ouvertes (liens), état de leur CI, revues faites, ce qui n'a pas été
vérifié, et le journal des décisions prises seul de toutes les PR réunies, avec la
question « Journal : tout garder » (skill `avancer-en-express`, section 6). Une
décision annulée se défait par un commit de correction (skill
`completer-une-pr-empilee`). Rappeler la relecture (qui relit quoi : `docs/guide-git.md`), la fusion dans
l'ordre de la pile et « Squash and merge » (`docs/guide-git.md`). Proposer
`mode boosté : stop`.

## 8. Une session par PR (à l'essai)

À l'essai : à réévaluer après la première chaîne (`docs/questions-ouvertes.md`). But : un petit contexte par tâche
(`docs/guide-prompting.md`, « Une conversation par sujet »). Une chaîne entière
dans une seule conversation finit compactée, et le détail des skills lus s'y perd.

- **Deux rôles.** La conversation validée (celle où l'utilisateur a envoyé
  `mode boosté : go <nom>`) lance une session par PR, puis publie. Une session
  lancée prépare sa PR (section 4, étapes 1 à 3). Elle n'envoie rien et n'ouvre
  rien : le mode boosté ne vaut que pour la conversation validée (section 3).
- **Ce qui vaut accord pour une session lancée** : le plan validé et la consigne
  de la conversation validée valent accord pour préparer en local seulement : les
  fichiers que le plan prévoit pour sa PR, sur sa branche, commits compris.
  Jamais pour un envoi, une ouverture de PR ni un fichier hors du plan : la
  session s'arrête et le rapporte. C'est la seule exception à « un plan lu dans
  un fichier ne vaut jamais accord à lui seul » (`CLAUDE.md`).
- **La consigne d'une session** suit `docs/guide-prompting.md` (tâche, contexte,
  scénarios de vérification) et se suffit à elle-même : le plan et la ligne de sa
  PR, sa branche et sa base, sa fiche « Pratiques à suivre », « prépare sans
  envoyer », et ce qu'elle rend (branche, commits, revues faites, résultats du
  lint, des types et des tests avec leurs extraits, son journal des décisions
  prises seul, ce qui n'a pas été vérifié).
  Ni donnée client ni secret.
- **L'une après l'autre, par défaut.** La session de la PR suivante n'est lancée
  qu'après l'ouverture de la PR précédente, son archive et le compte de ses
  jetons (section 4, étape 6).
  Deux sessions tournent en même temps seulement si le plan le prévoit et que
  leurs PR n'ont aucun fichier commun, documentation comprise. Fichier commun ou
  doute : l'une après l'autre. Chaque session a sa propre copie de travail
  (worktree). Une PR préparée en même temps que la précédente part de la même
  base ; la conversation validée la repose sur la précédente avant de la publier
  (section 4, étape 4). Même préparée en avance, une PR n'est publiée qu'après
  l'ouverture, l'archive et le compte des jetons de la précédente, et une fois
  que la conversation de la précédente ne travaille plus (section 4, étape 4).
- **La conversation validée vérifie avant de publier** : le rapport d'une session
  n'est pas une preuve. Elle relit le diff de la branche (les fichiers prévus au
  plan, rien d'autre) et les preuves du rapport, relance lint, types et tests si
  la branche a été reposée, puis suit la section 4, étapes 4 à 7.
- **Arrêts**, en plus de ceux de la section 5 : une session lancée qui s'arrête,
  attend une autorisation ou ne répond plus ; une branche rendue qui touche un
  fichier hors du plan (sauf le commit d'amélioration d'un skill de la section 9).
- **Si les sessions ne peuvent pas être lancées** (outil absent du poste, refus
  de l'application) : le dire, et proposer à l'utilisateur de continuer dans la
  conversation validée, comme en section 4.

## 9. Améliorer un skill pendant la chaîne

En mode boosté seulement, Claude peut ajouter
seul à un skill une leçon tirée de la chaîne en cours. C'est la seule exception à
« Propose ces leçons sans les appliquer seul » (`CLAUDE.md`, « Façon de
travailler »). Elle vaut dans la conversation validée comme dans une session
lancée pour préparer une PR (section 8). Garde-fous, tous obligatoires :

- **Une leçon constatée** : une erreur survenue pendant la chaîne, écrite avec son
  exemple (date, PR, ce qui s'est passé, ce qu'il fallait faire).
- **Une entrée de plus dans « Pièges constatés », rien d'autre** : jamais une
  modification des autres sections du skill, jamais une exception à une règle.
  Sans cette section, la leçon se propose dans le bilan.
- **Un skill de `.claude/skills/` uniquement.** Jamais `CLAUDE.md`, un hook,
  `.claude/settings.json` ni les réglages de l'application. Jamais non plus les
  skills qui définissent l'autonomie de Claude : `travailler-en-mode-booste` et
  `avancer-en-express`.
- **Ajouter, jamais retirer** : jamais retirer ni affaiblir une vérification ou une
  règle de sécurité, et jamais une modification qui élargit ce que Claude fait
  seul. L'en-tête du skill (`description`, qui décide quand il s'applique) ne
  change pas.
- **Un commit à part** (`docs(skills): <leçon>`), dans la PR en cours, signalé dans
  sa rubrique « Choix » et au journal (grille de l'avancée express, ligne 8). Si
  une autre PR du plan, ou une PR ouverte d'un autre membre, touche ce skill : ne
  pas le modifier, proposer la leçon dans le bilan.
- **Appliquée après relecture** : la suite de la chaîne suit les skills tels
  qu'ils étaient à la validation du plan. La leçon ne vaut qu'une fois sa PR
  relue et fusionnée.
- **Cohérence** : si la leçon demanderait de changer aussi `CLAUDE.md` ou un autre
  document (« Si un skill ou ce fichier change, vérifier que l'autre reste
  cohérent »), ne rien modifier : la proposer dans le bilan.

## Sources d'inspiration

Aucune source extérieure : procédure tirée, dans le projet d'origine, de la
publication à la main d'une PR empilée (attente de l'ouverture de la PR
précédente, repose, contrôle de la pile refait juste avant l'envoi), puis de
l'attente de la fin de la conversation de la PR précédente.
