---
name: preparer-la-pr
description: "À suivre quand le code et ses tests sont au vert et qu'une PR se prépare, ou avant d'envoyer une branche ou de passer une PR en « prête à relire ». Revues dans l'ordre, description, contrôle de la pile, puis envoi, ouverture, archive, jetons et bienvenue.md, jamais sans accord."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Préparer la PR

## 1. Simplifier

Dès que le code et ses tests sont écrits et au vert, avant toute revue et toute
vérification finale : `/simplify` (intégré à Claude Code) vérifie la règle « moins
de code » et **modifie** le code. Plus tard, il obligerait à refaire ce qui a été
vérifié avant lui, en particulier une revue de sécurité.

Le proposer à chaque PR, avec un avis :

- **gain attendu** : nombre de lignes modifiées hors tests, migrations et
  documentation ; code déjà resserré ou non (échelle « moins de code » suivie) ;
  pistes probables ;
- **coût** : le passage de `/simplify` lui-même. Relancer les tests ne coûte
  presque rien ; une revue à refaire coûte cher (environ 100 000 tokens constatés
  pour un `/security-review`) ;
- **recommandation** : le lancer ou non, en une phrase.

Ne le lancer qu'après accord. Relire ses changements : les commentaires qui
expliquent un choix, les vérifications et les tests ne sont jamais retirés
(`CLAUDE.md`, « Avant d'écrire du code »). Puis relancer les tests, mypy et les
hooks avant les revues : une revue doit porter sur un code qui fonctionne.

## 2. Revues

**Avant de proposer ou de lancer une revue**, écrire dans le message où l'on en est
de l'ordre ci-dessous : la dernière étape faite (ou écartée par l'humain), et la
prochaine. Ne jamais lancer `/security-review` tant que `/simplify` et la relecture
structurelle ne sont, pour cette PR, ni faits ni écartés par l'humain. Le modèle de
PR reprend ces trois cases, dans cet ordre : le relecteur humain voit l'ordre suivi.
(Ajouté après deux ordres inversés dans le projet d'origine : une revue de sécurité
lancée avant la relecture structurelle est à refaire.)

Sur le code tel qu'il sortira de l'étape 1 : une revue faite avant une
simplification serait à refaire. Dans cet ordre (décidé le 11/11/2026) : la
relecture structurelle peut déplacer ou réorganiser du code, une revue de
sécurité faite avant elle serait à refaire ; les corrections de sécurité, elles,
sont en général petites et ne remettent pas la structure en cause.

1. Relecture structurelle : évaluer si elle est utile. Elle l'est si la PR crée un
   module, refond une partie existante, ou modifie plus d'environ 300 lignes hors
   tests et migrations. **Proposer** à l'humain de la lancer, en indiquant le
   critère rempli, les parties du code qui la justifient, et qu'elle consomme
   davantage d'utilisation de Claude. Si aucun critère n'est rempli, le dire en une
   ligne. Ne lancer le skill `relecture-structurelle` qu'après accord.
2. Si la relecture structurelle a fait changer du code : proposer un second
   `/simplify`, limité aux fichiers modifiés par ces changements, avec un avis
   (comme à l'étape 1). Une réorganisation peut laisser des répétitions ; la revue
   de sécurité, pas encore faite, n'est pas à refaire.
3. `/security-review` si la PR touche une zone sensible : connexion, droits,
   saisies, requêtes en base, fichiers, services extérieurs, montants, données
   personnelles. En dernier, sur le code qui sera relu par l'humain.
   Le code lancé sur un poste ou en CI sur une entrée venue d'un dépôt est
   aussi une zone sensible, réglages de Claude Code compris (`CLAUDE.md`,
   « Sécurité et données personnelles »).
   Avec le module « choix du modèle et de l'effort » (si
   `docs/choix-des-modeles.md` est dans le dépôt) : la revue se lance sur le
   modèle, à l'effort et sur le périmètre que fixe sa section 3.3, pas d'office
   dans la session qui a écrit le code.
4. Corrections de sécurité : chacune prouvée par un test qui échoue avant la
   correction (skill `corriger-un-bug`). Relire seulement les lignes qu'elles
   changent, pas toute la PR. Jamais de `/simplify` après : il pourrait retirer une
   protection, et la revue de sécurité serait à refaire.

**Règle d'arrêt.** Une étape ne se relance que sur ce qui a changé depuis elle, et
au plus un tour supplémentaire (le second `/simplify`, la relecture des corrections
de sécurité). Ce tour n'est jamais déclenché automatiquement : il est proposé avec
un avis et lancé après accord de l'humain. Si une correction en entraîne encore une
autre, s'arrêter et le signaler dans la rubrique « Non vérifié / risques » de la
PR : la relecture humaine tranche, elle reste le dernier filet (`CLAUDE.md`). Pour
un membre qui relit lui-même ses PR, ce filet est sa propre relecture d'ensemble,
avant de fusionner (`docs/guide-git.md`, « Faire relire »).

## 3. Vérifications finales

Après les revues, pour que leurs corrections soient vérifiées une seule fois.
Lancer et noter le résultat (commande et extrait) :

- `pre-commit run --all-files`, qui ne voit que les fichiers déjà suivis par Git :
  pour les nouveaux fichiers, `pre-commit run --files <fichiers>` (constaté le
  11/11/2026) ;
- ruff, mypy et pytest pour les parties concernées (`backend/`, et tout autre projet Python du dépôt) ;
- les tests des hooks et des scripts des skills, chacun avec son chemin, depuis la
  racine du dépôt : `pytest -p no:cacheprovider -q .claude/hooks/tests`, et avec le
  module « conversations et jetons »,
  `pytest -p no:cacheprovider -q .claude/skills/archiver-les-conversations/tests`
  (Faker requis). Un `pytest` sans chemin ne les collecte que si la configuration
  pytest du dépôt les nomme (`testpaths`) ;
- `makemigrations --check` si des modèles ont changé ;
- eslint et le build pour `frontend/`, s'il est concerné.

Corriger avant d'aller plus loin. Ne jamais désactiver une vérification pour passer.

Toute vérification ajoutée ou modifiée par la PR (étape de CI, hook pre-commit, règle
de lint, test de configuration) est prouvée par un essai qui échoue : un fichier piège
ou une valeur fausse doit la faire passer au rouge, puis l'essai est retiré. Une
vérification qui n'a jamais échoué n'est pas prouvée. L'essai et son résultat vont
dans les scénarios de vérification de la PR.

## 4. Contrôles

- Les cases « Points d'attention pour le relecteur » du modèle
  `.github/pull_request_template.md` : chacune vérifiée avant d'être cochée. Une case
  sans objet est cochée, avec « sans objet » et pourquoi : une case vide veut dire
  « pas encore vérifié ».
- Raccourcis ajoutés : `git grep -n "RACCOURCI"` sur les fichiers modifiés, hors
  `docs/archives/` (les conversations archivées citent le marqueur).
- Liste de contrôle de l'étape en cours : les cases concernées sont satisfaites.
- Une PR = un sujet : si la branche mélange plusieurs sujets, proposer de la découper.
- Documentation (`CLAUDE.md`, « Documentation du projet ») : chaque décision prise
  dans la PR est consignée dans le document que désigne l'index
  (`docs/index-des-documents.md`), chaque tâche remise à plus tard dans la liste de
  contrôle de l'étape concernée, le statut de l'étape à jour dans la feuille de
  route. Rien ne vit seulement dans la description de la PR.
- `docs/bienvenue.md` : chaque PR a son entrée, quel que soit son auteur (chaque
  membre doit savoir ce qu'ont fait les autres). En préparer le texte selon le mode
  d'emploi en tête du document : le lien vers la PR sur la ligne de son étape dans
  « Où en est le projet », une seule ligne d'environ 40 mots dans « Depuis la
  dernière étape close », jamais de récit, et « Ce qui t'attend » ajusté. Préparer
  aussi, dans le même commit : le retrait des lignes déjà lues par l'auteur de la
  PR (celles dont toutes les PR sont d'autres membres, et qu'il a lues :
  `uv run --no-project --python 3.12 python -I .claude/hooks/welcome.py removable`,
  avec les modules « garde-fous de Claude Code » et « PR empilées » ; sans eux,
  l'auteur repère lui-même les lignes qu'il a lues),
  puis, si le fichier dépasse 1 000 mots affichés (hors le mode d'emploi et les
  adresses des liens ; `… welcome.py count`), le regroupement des plus anciennes
  lignes par sujet et par auteur, les 5 plus récentes restant entières. Le
  contrôle au commit (pre-commit) refuse un fichier trop long. Une PR de clôture d'étape résume l'étape en une
  ligne et vide « Depuis la dernière étape close ». Rien n'est écrit dans le
  fichier ici : le texte est présenté avec la description, puis committé à
  l'ouverture de la PR, avec son vrai numéro (section 6). Écrite plus tôt, l'entrée n'a pas de numéro, et
  sur une branche à mettre à jour elle fait un conflit. Ces changements n'arrivent dans
  `main` qu'à la fusion, donc au bon moment.
- Conversations et jetons Claude Code (module « conversations et jetons ») : rien à
  faire ici. Ils sont archivés et comptés à la publication de la PR, sous le
  même accord (section 6). Vérifier seulement que le membre a dit s'il archive ses
  conversations (mémoire de Claude ; sinon lui demander).

## 5. Description

- **Lire** `.github/pull_request_template.md` et remplir chaque rubrique, sans en
  recopier ni en supprimer : une rubrique sans objet porte « sans objet » et pourquoi.
- Personnaliser la rubrique « Pour relire cette PR avec Claude Code » : le vrai nom
  de la branche ; par où commencer (le commit ou le fichier qui donne la clé de la
  PR) ; les vérifications que seul le relecteur peut faire (scénarios non cochés). Si
  la personne qui relit découvre le projet ou y revient après une absence, ajouter une
  étape : commencer par « Je me replonge dans le projet, fais-moi le point ».
- Reprendre les éléments du plan validé : ce qui est touché, les choix, ce qui peut
  casser, les scénarios de vérification avec leur preuve, les raccourcis, ce qui n'a
  pas été vérifié.
- Rubrique « Consignes du dépôt appliquées » : les remplacements des `DEPOT.md`
  annoncés dans le plan et ceux appliqués en route, chacun avec son risque, puis
  les contradictions non déclarées rencontrées (`CLAUDE.md`, « Consignes du
  dépôt ») ; « sans objet » si le dépôt n'a pas de `DEPOT.md`.
- Titre au format des commits, en français : `feat(reports): ajoute l'export PDF`.

## 6. Publication

L'ordre complet, de la demande d'accord au second envoi. C'est le seul endroit qui
le donne : `CLAUDE.md`, `docs/guide-git.md` et les skills des modules y renvoient.
Les étapes marquées d'un module ne valent que si ce module est installé ; leur
détail est dans le skill du module, leur place dans l'ordre est ici.

Avec le module « mode boosté », l'ordre de l'étape 3 reste le même ; les différences
(pas de demande d'accord, contrôle de la pile juste avant l'envoi, renommage en fin
de chaîne, forme de l'ouverture et de la description) sont dans le skill
`travailler-en-mode-booste`, section 4, étape 6, et nulle part ailleurs.

1. **Contrôle de la pile, juste avant de demander l'accord** (module « PR
   empilées »). Dans le projet d'origine, des branches préparées hors du haut de
   la pile ne se sont vues qu'après l'ouverture, au refus de l'archive, d'où une
   mise à jour de la PR et un conflit dans `docs/bienvenue.md`. Après un
   `git fetch` :

   ```bash
   uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/stack_status.py
   ```

   Il vérifie la branche ouverte (`--branch <branche>` pour une autre) et ne fait que
   lire. Il dit où est le haut de la pile sur GitHub (la PR qui ne sert de base à
   aucune autre, place réservée comprise), si la branche est posée dessus, et quelles
   autres branches locales non envoyées partent du même point. Sa sortie est
   recopiée dans la demande d'accord.
   - **0** : la branche est posée sur le haut de la pile, demander l'accord (étape 2).
   - **1** : ne pas demander l'accord d'envoyer. Dire où est la branche et proposer
     de la mettre à jour avec la commande affichée, ou de suivre le skill
     `completer-une-pr-empilee` s'il s'agit d'une PR du milieu de la pile. La
     commande est une repose pour une branche jamais envoyée, une fusion pour une
     branche déjà sur GitHub, qui ne se réécrit plus (`docs/guide-git.md`, « PR
     empilées », « Mettre à jour une PR empilée »). Elle se lance après accord,
     puis les tests sont relancés (le code a changé de base) et le contrôle aussi.
   - **2** : GitHub ou Git n'a pas permis de vérifier. Faire ce que dit le message,
     puis relancer ; jamais de demande d'accord sans contrôle.
   - Une autre branche locale non envoyée part du même point : le signaler. La
     seconde branche se pose sur la première : par une repose tant qu'elle n'est
     pas envoyée, par une fusion une fois envoyée ; convenir de l'ordre avec
     l'humain.
   - Plusieurs hauts sans l'étiquette `pile-parallele` : code 1, même si la
     branche est sur l'un d'eux. Ne pas demander l'accord ; dire quelles PR sont
     en cause et proposer de remettre la pile en une seule ligne
     (`docs/guide-git.md`, « PR empilées »). Poser l'étiquette sur une seconde
     pile voulue est une décision humaine.
2. **Demande d'accord** : présenter le titre, la description, la sortie du contrôle
   s'il y en a un, et le texte prévu pour `docs/bienvenue.md` (section 4). Si la PR
   a été réservée au début (module « PR empilées », étiquette `en-preparation`,
   skill `preparer-une-modification`, section 7), l'accord porte sur son passage
   en « prête à relire » : à l'étape 3, l'envoi est un envoi normal, et l'ouverture
   devient
   `gh pr edit <n> --remove-label en-preparation --title "<titre sans [WIP]>" --body-file <fichier>`.
   Cette commande remplace la description de la réservation : la description
   complète reprend ses cases « À faire après l'ouverture », cochées une fois
   l'étape faite, ou en « Reporté — » (étape 3, ci-dessous). Ne rien pousser et
   n'ouvrir aucune PR sans accord explicite. Ne jamais fusionner, ni activer la
   fusion automatique. Rappeler à l'humain de choisir « Squash and
   merge » au moment de fusionner (GitHub propose « Create a merge commit » par
   défaut).
3. **Un seul accord couvre toute la suite**, dans cet ordre, pour éviter un second
   échange :
   1. envoi de la branche (`git push -u origin <branche>` au premier envoi) ;
   2. ouverture de la PR, qui vise `main`, ou la branche du haut de la pile si
      l'équipe empile ses PR ;
   3. renommage de la conversation : « PR #N : sujet », sujet en minuscules
      (exemple : « PR #19 : export PDF des rapports »). On retrouve ainsi la
      conversation d'une PR dans la liste des sessions, et l'export qui suit porte
      ce nom. Si la conversation porte déjà une PR, ajouter le nouveau numéro et le
      nouveau sujet à la suite, dans l'ordre d'ouverture (« PR #19, #38 : export
      PDF, nommage des conversations ») ; mieux, un nouveau sujet s'ouvre dans une
      nouvelle conversation (`docs/guide-prompting.md`, « Une conversation par
      sujet ») ;
   4. archive des conversations, si le membre les archive, avec sa vérification
      (skill `archiver-les-conversations`), dans un commit à part ;
   5. comptage des jetons pour tous les membres (même skill), dans un commit à
      part ;
   6. `docs/bienvenue.md` : la ligne préparée en section 4, avec le vrai numéro, et
      le retrait des lignes lues et le regroupement présentés avec elle, dans un
      commit à part (`docs: ajoute la PR #N à bienvenue.md`) ;
   7. second envoi (`git push origin <branche>`, normal).

   Chaque envoi et l'ouverture de la PR se lancent seuls, sur une ligne simple,
   la description passant par `--body-file <fichier>`. Ils se lancent depuis la
   copie de travail de la PR (le dossier de sa branche), sous ces formes exactes,
   rien avant ni après sauf `2>&1` et `| tail -N` :

   - `git push -u origin <branche>` au premier envoi, puis `git push origin
     <branche>` ;
   - `gh pr create --head <branche> --base <main ou haut de la pile> --title
     "<titre>" --body-file <fichier>` (étiquettes en plus selon le cas) ;
   - `gh pr edit <n> --remove-label en-preparation --title "<titre>"
     --body-file <fichier>` pour une PR réservée.

   Depuis un autre dossier : `git -C <copie de travail de la PR> push …`, jamais
   `cd <dossier> && git push`. Avec le module « garde-fous de Claude Code », le
   hook `push_guard.py` refuse toute autre forme (`docs/outils.md`, « Mode
   boosté », « Forme simple ») ; en mode boosté, tout envoi forcé est refusé. Un
   refus de forme se corrige et se relance une fois ; un second refus se signale
   à l'utilisateur.

   Après l'ouverture, le hook `pr_followup_guard.py` rappelle les étapes 3 à 6
   avec le numéro de la PR, et `push_guard.py` refuse le second envoi tant
   qu'une étape n'est ni faite ni inscrite en « Reporté — » ou « Sans objet — »
   dans la description (`docs/outils.md`, « Suite de l'ouverture d'une PR »). Un
   refus se règle en faisant l'étape, jamais en contournant le hook. Un test du
   hook vérifie que chaque case montrée par un skill ou un document est acceptée
   par le garde-fou.

   Une étape remise à plus tard (archive refusée sur une branche plus ancienne
   que le pilote de fusion des archives, jetons…) : une case non cochée dans la
   description de la PR concernée, visible de toute l'équipe, jamais seulement
   dans la mémoire de Claude d'un poste. La case commence par un marqueur fixe,
   l'étape, puis la raison, pour qu'un humain comme un outil la retrouvent (un
   test du hook lit ces deux exemples) :

   ```text
   - [ ] Reporté — archive : refusée par stack_check.py (branche plus ancienne que le pilote de fusion des archives)
   - [ ] Sans objet — jetons
   ```

   Quand l'étape est faite sur une autre PR, la case « Reporté » n'est pas
   cochée : elle est remplacée par une case cochée qui nomme cette PR, numéro
   obligatoire, complément libre après lui (une case « Reporté » cochée fait
   refuser l'envoi ; dans le projet d'origine, elle a bloqué toute une série de
   PR) :

   ```text
   - [x] Archivé — sur la PR #42
   - [x] Jetons — comptés sur la PR #42
   ```

   Le numéro de la PR elle-même n'est permis qu'à une branche plus ancienne que
   le pilote de fusion des archives dont l'étape a été faite sur sa propre
   branche, avant l'ouverture : elle ne peut plus archiver sur sa branche, et le
   hook ne compte que les commits faits après l'ouverture. Une PR plus récente
   refait l'archive et le comptage après l'ouverture (export à chaque
   publication, ci-dessous), jamais une case avec son propre numéro (relevé par
   une revue de sécurité). Ces cases s'écrivent dans la description telles
   quelles, jamais dans un bloc de code ni un commentaire HTML : le hook ne les
   y lit pas.

   Avec le module « garde-fous de Claude Code », le hook lit la description sur
   GitHub au moment de l'envoi : seule une case qui commence exactement par
   « - [ ] Reporté — <étape> : <raison> » (non cochée, raison non vide) ou
   « - [ ] Sans objet — <étape> » vaut report, et une case cochée « Archivé — sur
   la PR #N » ou « Jetons — comptés sur la PR #N » vaut étape faite ; les cases
   d'une réservation n'en valent pas, ni une case cachée dans un bloc de code ou
   un commentaire HTML. Dans le projet d'origine, l'archive, les jetons et le renommage ont
   été oubliés à l'ouverture d'une PR : ces cases, puis un hook qui les lit, en
   sont nés.

   L'archive et le comptage se font sur la branche de la PR, même au milieu de la
   pile : le pilote de fusion des archives règle leur fusion dans les PR du dessus
   (skill `archiver-les-conversations`, section 2). S'arrêter et demander
   seulement si la vérification des données personnelles de l'archive affiche une
   valeur inconnue, ou si le contrôle avant écriture refuse (branche plus ancienne
   que le pilote : archive reportée, avec sa case, sur une PR au-dessus d'elle,
   puis la case « Archivé — sur la PR #N » une fois faite ; pilote non réglé sur le
   poste : proposer les deux commandes du message). Un export à chaque
   publication, après l'ouverture : il contient la conversation jusqu'à
   l'ouverture, et le suivant l'actualise.

## Sources d'inspiration

Idées réécrites avec nos mots ; merci à leurs auteurs pour leur travail et leur partage.

- pstack de Lauren Tan (`cursor/plugins`, licence MIT) : rubriques de la description.
- everything-claude-code d'affaan-m (licence MIT) : vérifications finales avant la PR.
