---
name: travailler-en-mode-booste
description: "À suivre quand un membre veut enchaîner plusieurs PR en mode boosté, ou envoie « mode boosté : go <nom> ». Plan dans docs/plans-boost/, PR ouvertes sans accord à chaque PR, problèmes tranchés par l'option la plus prudente, pauses fixées par le plan."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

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

La chaîne avance sans supervision : un problème rencontré est tranché seul, avec
l'option la plus prudente, et l'humain vérifie en fin de chaîne ; seuls les cas de
la liste « Arrêts » attendent l'utilisateur (section 5).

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
  la précédente. Une pile à deux hauts se règle avant d'écrire le plan
  (`docs/guide-git.md`), jamais par une exception écrite dans le plan.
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
- **Fichiers générés** : ce qu'une PR touche comprend les fichiers à régénérer
  (fichiers générés du projet et leurs commandes : valeur du dépôt
  « fichiers-generes », dans `DEPOT.md`, par exemple le schéma de l'API et les
  types de l'interface), que la CI contrôle. Constaté dans
  le projet d'origine : une PR publiée sans ses types générés a arrêté la chaîne.
- **Outils requis, vérifiés avant la validation** : le plan note, PR par PR, les
  outils et les versions qu'elle utilisera (outils du projet : valeur du dépôt
  « outils-du-projet », dans `DEPOT.md`, par exemple Node, Docker, uv), avec la commande lancée et sa sortie (section
  « Outils requis » du modèle). Un outil absent ou à la mauvaise version se règle
  avant la validation.
- **Changement de visibilité ou de droits** : le plan cherche tous les appelants
  de la fonction modifiée (`git grep -n <fonction>`) et note la réponse actuelle
  de chacun (200 avec une liste vide, 400, 404) avant d'écrire les scénarios.
  Constaté dans le projet d'origine : un plan attendait un 404 là où la règle
  existante répondait une liste vide (200), et une PR a changé un 400 en 404 que
  le plan n'avait pas prévu, une autre fonction passant par celle qu'elle
  modifiait. Il fallait lister dans le plan les appelants et leur réponse.
- **Nouvelle table : ce qu'exigent les tests communs à toutes les tables** (avec
  le module backend) : une PR qui crée une table prévoit aussi les données de
  test que ces tests exigent : une ligne par locataire fictif dans les données de
  test, exigée par le test de la Row-Level Security, et ce que la configuration
  commune des tests prépare. Constaté dans le projet d'origine : une PR qui ne le
  prévoyait pas a fait échouer deux tests de la Row-Level Security, et la chaîne
  s'est arrêtée.
- **Choix sensibles en toutes lettres** : un choix en zone sensible que la PR
  devra faire s'écrit dans le plan tel que le code l'écrira (type de verrou,
  filtre, réponse d'erreur), pas seulement son intention. Un choix que le plan ne
  fixe pas est tranché seul (section 5), mais un plan précis évite la ligne « à
  valider ».
- **Pause** : le plan peut fixer, sur une ligne à part, « Pause : toutes les N
  PR », N de 1 à 10. Sans cette ligne, la pause reste à 5 ; une autre valeur fait
  refuser le plan par le hook (`docs/plans-boost/README.md`).
- **Sessions** : le plan dit quelles PR se préparent l'une après l'autre, et
  lesquelles peuvent se préparer en même temps (section 8).
- Présenter le plan dans la conversation (reformulation en trois parties, ce qui
  sera touché, ce qui peut casser), puis donner le message à envoyer, **seul dans
  son message** : `mode boosté : go <nom>`, dans une nouvelle conversation (puce
  « Le plan dans une conversation, la publication dans une autre »).
- **Juste avant de donner ce message**, refaire `git fetch` puis
  `stack_status.py` : si le haut de la pile a changé depuis l'écriture du plan,
  corriger la base de la PR 1 avant de le faire valider.
- **Le plan dans une conversation, la publication dans une autre** : la
  conversation qui écrit le plan s'arrête une fois le plan définitif présenté,
  retouches comprises. L'utilisateur envoie `mode boosté : go <nom>` dans une
  nouvelle conversation, ouverte dans le dossier où se trouve le plan : elle
  devient la conversation validée et ne fait que publier (sections 3, 4 et 8),
  sauf le repli de la section 8. La validation reste ce message de l'utilisateur.
  Constaté dans le projet d'origine : une conversation qui portait le plan, ses
  discussions et la publication dépassait 400 000 jetons de contexte, relus à
  chaque réponse.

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
  plan modifié suspend le mode boosté (tout envoi refusé). L'empreinte porte sur
  le texte aux fins de ligne LF : le même plan dans une copie Windows (CRLF) n'est
  pas une modification. Un changement se présente à l'utilisateur, qui le
  revalide par le même message.
- **Réserver toute la chaîne dès « activé »**, avant de lancer la moindre
  session : les autres membres voient la chaîne sur GitHub et se posent au-dessus
  de sa dernière PR. Une PR de la chaîne intègre ensuite la précédente par une
  fusion, sans réécrire sa branche : les PR posées au-dessus restent justes
  (`docs/guide-git.md`, « Mettre à jour une PR empilée »).
  1. `git fetch`, puis `stack_status.py` : la base de la PR 1 doit être le haut
     de la pile. Sinon, c'est un changement du plan : ne rien réserver, le dire.
  2. Pour chaque PR, dans l'ordre : `git switch -c <branche> <base>`, puis
     `git branch --unset-upstream` ; premier commit : le plan pour la PR 1
     (`docs: ajoute le plan du mode boosté <nom>`), un commit vide pour les
     suivantes (`chore: réserve la place de <sujet> dans la pile`) ; envoi
     `git push -u origin <branche>` ; ouverture `gh pr create --head <branche>
     --base <base du plan> --label "mode boosté" --label en-preparation --title
     "[WIP] <titre>" --body-file <fichier>`, avec la description de réservation
     (skill `preparer-une-modification`, section 7) et la ligne « Chaîne du mode
     boosté `<nom>`, PR k sur N ».
  3. Une fois toute la chaîne réservée, libérer la dernière branche :
     `git switch --detach` dans la copie de travail de la conversation validée.
     Git refuse d'ouvrir une branche déjà ouverte dans une autre copie de
     travail : sans cela, la session de la dernière PR ne peut pas ouvrir la
     sienne (section 8). Piège constaté dans le projet d'origine.
  4. Le hook ne compte pas ces ouvertures pour la pause : il compte le passage
     en « prête à relire » (section 4, étape 6).
- Arrêt : `mode boosté : stop`. Une nouvelle conversation repart en mode normal,
  y compris une session lancée par la conversation validée (section 8) : elle
  n'envoie rien, mais prépare sa PR en avancée express (skill
  `avancer-en-express`, section 1).

## 4. Pour chaque PR, dans l'ordre du plan

Avec une session par PR (section 8), les étapes 1 à 3 se font dans la session de
la PR, les étapes 4 à 7 dans la conversation validée.

1. **Branche** : la branche réservée (section 3), `git switch <branche>`. Si la
   PR précédente a reçu des commits depuis la réservation, l'intégrer d'abord
   par une fusion (étape 4). Le plan est déjà committé dans la PR 1 : le
   relecteur voit ce qui a été validé.
2. **Travail** : skills habituels (`preparer-une-modification`, dont le plan validé
   tient lieu de validation, `ecrire-des-tests`, `corriger-un-bug`…). Lint, types,
   tests. En avancée express : chaque décision prise seul s'inscrit au journal,
   dans le brouillon de la description de la PR (skill `avancer-en-express`,
   section 5) ; ses cas « Humain » suivent la section 5 de ce skill : tranchés
   seul, avec une ligne « à valider », ou arrêt.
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
   commits (archive, jetons, `bienvenue.md`) après la fusion : attendre, et la
   revérifier juste avant la fusion (constaté dans le projet d'origine : une PR
   était ouverte et son commit `bienvenue.md` envoyé, mais sa conversation
   travaillait encore). Puis intégrer la précédente : `git fetch`,
   `git switch <branche>`, `git merge --no-edit origin/<précédente>` (une branche
   envoyée ne se réécrit jamais), puis relancer lint, types et tests : le code a
   changé de base. Conflit : Claude le résout, et le commit de fusion est « à
   valider » (section 5).
5. **CI des PR déjà ouvertes** : une lecture, sans attendre ni relancer
   (`gh pr checks <n>`). Rouge : comme un test rouge (section 5), deux essais de
   correction, puis signalé dans la description de la PR et en tête du bilan ; la
   chaîne continue. En cours : continuer, la lecture suivante
   la verra.
6. **Publication** : skill `preparer-la-pr`, section 6, seul endroit qui donne
   l'ordre, avec ces différences.
   - Le contrôle de la pile se fait **juste avant l'envoi** : `git fetch`, puis
     `stack_status.py`. La PR précédente peut avoir été renvoyée pendant les
     vérifications (constaté dans le projet d'origine) ; une sortie 1 se traite comme à
     l'étape 4 (fusion, vérifications, nouveau contrôle), deux fois au plus.
   - Pas de demande d'accord (étape 2) : la validation du plan en tient lieu. Les
     étapes 3.1, 3.2 et 3.4 à 3.7 s'enchaînent dans l'ordre de `preparer-la-pr`,
     **sans le renommage de la conversation** (étape 3.3), fait une seule fois en
     fin de chaîne (section 7 : une demande d'autorisation au renommage
     arrêterait la chaîne).
   - Ouverture : la PR est déjà ouverte (réservation, section 3). Elle passe en
     « prête à relire » par `gh pr edit <n> --remove-label en-preparation
     --title "<titre>" --body-file <fichier>` (numéro écrit, titre sans
     « [WIP] »). C'est ce passage que le hook compte pour la pause du plan. Une
     PR dont un test reste rouge ne passe pas en « prête à relire » (section 5).
   - **Forme simple** (`preparer-la-pr`, étape 3 ; détail dans `docs/outils.md`,
     « Mode boosté », « Forme simple ») : une forme refusée par le hook est
     corrigée et relancée une fois ; un second refus arrête la chaîne
     (section 5). **Un envoi est toujours seul dans sa commande** : ni
     `cd … &&` devant, ni retouche de la description dans la même commande.
   - **Commande et dossier de chaque envoi** : chaque envoi se lance depuis la
     copie de travail de la PR (le dossier de sa branche), seul sur sa ligne,
     sous l'une de ces formes exactes, rien avant ni après (sauf `2>&1` et
     `| tail -N`) :
     - envoi : `git push -u origin <branche>` (le premier), puis
       `git push origin <branche>` ;
     - réservation : la commande `gh pr create` de la section 3 ;
     - passage en « prête à relire » : `gh pr edit <n> --remove-label
       en-preparation --title "<titre>" --body-file <fichier>`.

     Depuis un autre dossier : `git -C <copie de travail de la PR> push …`, seule
     option globale admise avec `--no-pager`. Jamais `cd <dossier> && git push`.
   - Description : première ligne « > PR ouverte en mode boosté, plan
     `docs/plans-boost/<nom>.md` validé le <date> par <prénom> » ; la rubrique
     « Choix » dit ce que le plan avait décidé d'avance (revues).
7. **PR suivante** : sa branche réservée intègre la pointe de celle-ci par une
   fusion, après le second envoi (étape 4).

## 5. Tranché seul, ou arrêt

**Tranché seul.** Dans ces cas, Claude ne s'arrête pas. Il prend l'option la plus
prudente, la prouve par un test quand elle touche le code, la met dans son propre
commit (défait par `git revert`) et l'inscrit au journal avec « à valider » dans
la colonne « Avis du membre » (skill `avancer-en-express`, section 5). Ces lignes
viennent en tête du bilan (section 7).

- fichier non prévu au plan qui sert la PR (données de test, fichier généré,
  document qu'une règle désigne), jamais un fichier de la liste des arrêts ;
- choix en zone sensible ou d'isolation que le plan ne fixe pas en toutes
  lettres (verrou, filtre, droit, réponse d'erreur) : l'option qui donne le moins
  d'accès et garde l'isolation ;
- montants et calculs : `Decimal`, l'option la plus prudente, un test qui la
  montre ;
- choix fixé par le plan qui se révèle faux : noté au journal ; le plan ne
  change pas (le hook suspendrait le mode boosté) ;
- faille trouvée par `/security-review`, même si sa correction sort du sujet de
  la PR : corrigée, prouvée par un test qui échoue avant la correction (skill
  `corriger-un-bug`) ;
- test, vérification ou CI au rouge : deux essais de correction ; ensuite,
  jamais affaibli ni désactivé (`CLAUDE.md`, « Tests »). La PR reste
  « en-preparation » : pas de passage en « prête à relire », donc non comptée
  pour la pause. Le test rouge est décrit dans sa description et en tête du
  bilan, et la chaîne continue sur les PR suivantes. Une CI au rouge sur une PR
  déjà « prête à relire » se signale de même ;
- conflit en intégrant la PR précédente (section 4, étape 4) : Claude le résout
  en gardant les deux apports, dans l'ordre de la pile ; le commit de fusion est
  « à valider ». Fichiers de jetons ou de conversations : un conflit se règle
  selon le skill `archiver-les-conversations`, section 2 (pilote non réglé,
  dont le réglage demande l'accord du membre, ou pilote réglé qui échoue),
  jamais de résolution à la main ;
- refus de forme du hook (« forme simple ») : la commande est corrigée et
  relancée une fois ;
- question pour le responsable métier : la proposition la plus prudente est
  appliquée, marquée en attente, et le point s'ajoute à `docs/points-a-valider.md` ;
- question ouverte : la réponse la plus prudente est appliquée, la question
  reste dans `docs/questions-ouvertes.md` ;
- revue que le plan ne prévoit pas mais qu'une règle demande (`/security-review`
  sur une zone sensible) : lancée, dans l'ordre de `preparer-la-pr` ;
- découpage d'un fichier à proposer, tâche nouvelle repérée en passant : notés
  au bilan, pas faits.

**Arrêts.** La chaîne s'arrête dans chacun de ces cas. Claude dit où il en est
(branches envoyées, PR ouvertes, ce qui reste au plan) et attend l'utilisateur :

- ce qui approche la ligne rouge produit (`CLAUDE.md`) ;
- nouvelle dépendance, outil, plugin, ou tout téléchargement ;
- données personnelles (collecte, conservation, journalisation ; valeur inconnue
  dans la vérification d'une archive, skill `archiver-les-conversations`,
  section 3) et secrets ; un incident de sécurité s'inscrit aussitôt dans
  `docs/securite.md` ;
- `CLAUDE.md`, hooks, `.claude/settings.json`, réglages de l'application,
  mémoire de Claude (sauf la leçon ajoutée à un skill, section 9) ;
- action irréversible (grille de l'avancée express, ligne 19) ;
- refus de fond d'un hook : branche hors du plan, envoi vers `main`, fusion, PR
  inconnue, plan modifié… ; ou second refus de forme ;
- refus du contrôle de la pile (sortie 2, ou sortie 1 après deux mises à jour) ;
- panne technique qui persiste après une relance : outil, réseau, session lancée
  qui s'arrête ou ne répond plus (section 8) ;
- **pause du plan** : après la publication complète de la N-ième PR ouverte
  depuis la validation (ligne « Pause : toutes les N PR » du plan, 5 sans cette
  ligne), s'arrêter avant de commencer la suivante et demander s'il faut
  continuer. Pour continuer, l'utilisateur renvoie `mode boosté : go <nom>`. Le
  hook refuse de toute façon l'ouverture suivante.

Jamais : contourner un refus, modifier le plan pour passer, réessayer un refus de
fond sous une autre forme. Fusionner une PR reste interdit.

## 6. Ce que le hook vérifie

Détail et limites : `docs/outils.md`, « Mode boosté ».

| Commande de Claude | Hors mode boosté | En mode boosté |
|---|---|---|
| Envoi vers `main` (`HEAD:main`, `--all`, `--mirror` compris) | refusé | refusé |
| Envoi vers une autre branche | laissé à la règle d'accord | refusé |
| Envoi vers une branche `boost/` | confirmation demandée à l'utilisateur | accepté si la branche est au plan, sous la forme `git [-C <dossier>] push [-u] origin <branche>` ; tout envoi forcé est refusé |
| `gh pr create` | laissé à la règle d'accord (confirmation pour une branche `boost/`) | accepté si la branche est au plan, avec sa base et l'étiquette ; avec `en-preparation` (réservation), non compté ; sinon refusé au-delà de la pause du plan sans nouvelle validation |
| `gh pr edit <n> --remove-label en-preparation` | laissé à la règle d'accord | compté pour la pause, refusé au-delà de la pause du plan sans nouvelle validation ; refusé sans numéro, ou pour une PR que le suivi du poste ne connaît pas |
| `gh pr merge`, fusion automatique | refusé | refusé |
| Envoi ou ouverture de PR sans la forme simple (section 4, étape 6) | refusé | refusé (refus de forme : corrigé et relancé une fois, section 5) |

Restent interdits en mode boosté, comme toujours : fusionner, activer la fusion
automatique, pousser sur `main`, pousser hors des branches du plan, envoyer en
forcé une branche d'un autre membre, sauter une étape de `preparer-la-pr`.

## 7. Fin de la chaîne

Renommer la conversation, une seule fois, avec toutes les PR ouvertes, dans
l'ordre (« PR #70, #71, #72 : sujet », skill `preparer-la-pr`, section 6).
Renommer aussi chaque session lancée (section 8) au nom de sa PR (« PR #71 :
sujet ») : sans cela, rien ne la relie à sa PR dans la liste des conversations.
Pour
que ce renommage ne demande rien, l'utilisateur autorise une fois pour toutes
l'outil de renommage de l'application (son réglage, sur son poste). Les archives
exportées pendant la chaîne portent l'ancien titre ; la suivante le corrige.

Bilan : en tête, les lignes « à valider » (section 5) et les PR restées
« en-preparation » avec leur test rouge ; puis PR ouvertes (liens), état de leur
CI, revues faites, ce qui n'a pas été vérifié, et le journal des décisions prises
seul de toutes les PR réunies, gardé d'office : sans réponse, tout est gardé ;
« annuler D3 » reste possible jusqu'à la fusion de la PR (skill
`avancer-en-express`, section 6). Une
décision annulée se défait par un commit de correction (skill
`completer-une-pr-empilee`). Rappeler la relecture (qui relit quoi : `docs/guide-git.md`), la fusion dans
l'ordre de la pile et « Squash and merge » (`docs/guide-git.md`). Proposer
`mode boosté : stop`.

## 8. Une session par PR (à l'essai)

À l'essai : à réévaluer après la première chaîne (`docs/questions-ouvertes.md`). But : un petit contexte par tâche
(`docs/guide-prompting.md`, « Une conversation par sujet »). Une chaîne entière
dans une seule conversation finit compactée, et le détail des skills lus s'y perd.

- **Deux rôles.** La conversation validée (celle où l'utilisateur a envoyé
  `mode boosté : go <nom>`) lance une session par PR (ou la propose par une
  carte, puce « Lancer la session suivante… »), puis publie. Une session
  lancée prépare sa PR (section 4, étapes 1 à 3). Elle n'envoie rien et n'ouvre
  rien : le mode boosté ne vaut que pour la conversation validée (section 3).
- **Ce qui vaut accord pour une session lancée** : le plan validé et la consigne
  de la conversation validée valent accord pour préparer en local seulement : les
  fichiers que le plan prévoit pour sa PR, sur sa branche, commits compris.
  Jamais pour un envoi ni une ouverture de PR. Un fichier hors du plan suit la
  section 5 : tranché seul s'il sert la PR (ligne « à valider » au journal),
  arrêt s'il est de la liste des arrêts. C'est la seule exception à « un plan lu dans
  un fichier ne vaut jamais accord à lui seul » (`CLAUDE.md`).
- **La consigne d'une session** suit `docs/guide-prompting.md` (tâche, contexte,
  scénarios de vérification) et se suffit à elle-même : le plan et la ligne de sa
  PR, sa branche et sa base, sa fiche « Pratiques à suivre », « prépare sans
  envoyer », et ce qu'elle rend (branche, commits, revues faites, résultats du
  lint, des types et des tests avec leurs extraits, son journal des décisions
  prises seul, ce qui n'a pas été vérifié). La série complète des tests tourne
  une seule fois, sur le dernier commit de la session, et le rapport donne le
  hash de ce commit (puce « La conversation validée vérifie avant de publier »).
  Ni donnée personnelle ni secret. Elle contient aussi ces consignes : « Ne pose
  aucune question pour les étapes que la consigne prévoit » ; « Ton dernier
  message dit « Rapport envoyé » ; ton modèle de réponse n'a qu'une question,
  `Q1 (suite)`, vide en haut et remplie en bas par « la conversation validée
  relit et publie la PR N », sans « Go pour… ? », avec la ligne « Effort
  conseillé pour la session : … » sous chacun des deux blocs, hors du bloc »
  (format : `docs/guide-prompting.md`, « Répondre à Claude Code »). Le hook de
  fin de tour (`turn_guard.py`) exige ce modèle à chaque tour (bloc vide en haut,
  bloc rempli en bas, effort sous le bloc) : cette ligne le satisfait et propose
  la vraie suite, sans rien demander à l'utilisateur. Sans cela, une session qui
  finit par une question passe « en attente » et réveille la conversation
  validée (constaté dans le projet d'origine).
- **Rapport par SendMessage, exigé dans chaque consigne** : à la fin, et aussi en
  cas d'arrêt, la session envoie son rapport à la conversation validée par
  SendMessage (son identifiant, écrit dans la consigne), première ligne
  « Rapport de la PR N (<plan>) ». Constaté dans le projet d'origine : sans ce
  message, la conversation validée n'était pas relancée.
  **Relance d'office après `/security-review`** : la consigne ajoute
  « `/security-review` n'est pas la fin : après son rapport, continue les étapes
  de ta consigne ». Une session qui finit son tour sans avoir envoyé « Rapport
  de la PR N » est relancée une fois, d'office, par SendMessage (« continue
  l'étape suivante de ta consigne »), sans attendre l'utilisateur ; si elle
  s'arrête de nouveau, c'est l'arrêt de la puce « Arrêts » ci-dessous. Piège
  constaté dans le projet d'origine : les trois sessions d'une chaîne ont rendu
  la main juste après le rapport de `/security-review`, sans envoyer leur
  rapport, l'une malgré une consigne qui l'interdisait ; il a fallu les relancer
  à chaque fois. **Contrôle automatique** : le hook de fin de tour
  `turn_guard.py` refuse une fois la fin du tour d'une session dont la consigne
  demande un rapport tant qu'aucun SendMessage « Rapport de la PR … » n'est
  parti (`docs/outils.md`, « Contrôles de fin de tour »). Pour qu'il la
  reconnaisse, la consigne cite « SendMessage » et le titre du rapport avec son
  numéro (« Rapport de la PR 4 (<plan>) »), et le rapport part par l'outil
  SendMessage, sa première ligne commençant par « Rapport de la PR ». Il ne
  tourne pas tant qu'un travail lancé en arrière-plan n'est pas revenu (tests en
  cours) : la session attend, Claude Code la relancera. La relance d'office
  reste, pour le cas où la session s'arrête de nouveau après ce refus.
- **Chaque session part de la branche réservée de sa PR**, posée sur le haut de
  la pile, qui contient les derniers skills et hooks : jamais `main` ni une
  ancienne copie, dont les règles seraient périmées. La consigne nomme ce dossier
  et sa branche ; la session lance `stack_status.py` au démarrage et s'arrête si
  sa branche n'est pas où le plan l'attend.
- **L'une après l'autre, par défaut.** La session de la PR suivante n'est lancée
  qu'après l'ouverture de la PR précédente, son archive et le compte de ses
  jetons (section 4, étape 6).
  Deux sessions tournent en même temps seulement si le plan le prévoit et que
  leurs PR n'ont aucun fichier commun, documentation comprise. Fichier commun ou
  doute : l'une après l'autre. Chaque session a sa propre copie de travail
  (worktree). Une PR préparée en même temps que la précédente part de la même
  base ; la conversation validée y intègre la précédente avant de la publier
  (section 4, étape 4). Même préparée en avance, une PR n'est publiée qu'après
  l'ouverture, l'archive et le compte des jetons de la précédente, et une fois
  que la conversation de la précédente ne travaille plus (section 4, étape 4).
- **La conversation validée vérifie avant de publier** : le rapport d'une session
  n'est pas une preuve. Elle relit le diff de la branche (les fichiers prévus au
  plan, rien d'autre) et les preuves du rapport, relance lint, types et tests si
  la branche a intégré la précédente, puis suit la section 4, étapes 4 à 7. Avant
  chaque publication, elle refait aussi les contrôles de la CI (fichier de la CI
  et contrôles des fichiers générés : valeur du dépôt « controles-de-la-ci »,
  dans `DEPOT.md`), sur la branche telle
  qu'elle sera envoyée. **Les tests ne tournent pas en double** : la série
  complète des tests passée par la session sur le hash de son rapport n'est
  relancée que si la branche a changé depuis ce hash (intégration de la
  précédente, commit ajouté) ou si un test a échoué ; les autres contrôles de la
  CI se refont. Piège constaté dans le projet d'origine : une session a lancé la
  série complète des tests (près de 15 minutes) sur un commit, puis la
  conversation validée l'a relancée sur le même commit.
- **Arrêts**, en plus de ceux de la section 5 : une session lancée qui s'arrête,
  attend une autorisation ou ne répond plus, après une relance ; une branche
  rendue qui touche un fichier hors du plan sans ligne « à valider » au journal
  qui le justifie, ou un fichier de la liste des arrêts (sauf le commit
  d'amélioration d'un skill de la section 9).
- **Lancer la session suivante quand l'application refuse** : l'application ne
  lance une session que dans un tour ouvert par un message de l'utilisateur,
  jamais dans un tour ouvert par le rapport d'une autre session. Toujours après
  la publication de la PR précédente (ouverture, archive, jetons). En cas
  d'arrêt de la section 5 : ni carte ni lancement ; une carte déjà proposée est
  retirée (`dismiss_task`), et si elle a déjà démarré, le dire.
  1. Tour ouvert par un message de l'utilisateur : la conversation validée
     lance la session (depuis la carte par son identifiant si une carte attend).
  2. Sinon : elle propose la session par une carte (`start_session`, à
     l'initiative de Claude), avec la consigne complète, et termine son tour en
     disant que la carte attend et que le mode boosté reste actif. Carte
     refusée par l'application : terminer le tour en demandant « Go PR N »,
     sans réessayer sous une autre forme (section 5).
  3. Carte invisible ou refusée : le message de l'utilisateur « Go PR N » la
     remplace. La conversation validée vérifie d'abord que N est la PR suivante
     du plan et que sa session n'a pas déjà démarré, puis la lance. « Go PR N »
     ne vaut que pour ce lancement : il n'active ni ne relance le mode boosté et
     ne lève pas la pause du plan.

  Jamais une session lancée ne lance la suivante, ni ne fait une action que
  l'application a refusée à la conversation validée (section 5 : jamais
  contourner un refus). Faire lancer la suite par une session de la chaîne a
  été écarté : même refus de l'application, et ce serait un contournement.
- **Remote Control des sessions lancées** : si la conversation validée a le
  Remote Control activé, chaque session qu'elle lance le reçoit aussi, juste
  après son lancement (règle et limites : `docs/guide-prompting.md`, « Le
  Remote Control suit les sessions lancées »). Sans cela, la session d'une PR
  reste invisible depuis le téléphone, et ses demandes d'autorisation bloquent
  la chaîne. Le lien n'est actif qu'à la fin du premier tour de la session, même
  si l'activation répond « on » avant : la conversation validée l'active aussi à
  la première note de la session et le relit (même passage du guide ; constaté
  dans le projet d'origine). Une activation refusée n'est pas un arrêt de la
  section 5 : le dire en une ligne et continuer.
- **Si les sessions ne peuvent pas être lancées** (outil absent du poste, refus
  de l'application dans un tour ouvert par l'utilisateur ; le refus dans un tour
  ouvert par un rapport se traite par la carte, puce précédente) : le dire, et
  proposer à l'utilisateur de continuer dans la conversation validée, comme en
  section 4.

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
précédente, intégration, contrôle de la pile refait juste avant l'envoi), puis de
l'attente de la fin de la conversation de la PR précédente.
