# Environnement de travail et outils

Comptes, vérifications automatiques, outils et cycle de travail. Complète
`docs/plan-et-decisions.md`.

À lire avant de configurer l'environnement, de proposer un outil ou une dépendance,
et quand la CI échoue. À mettre à jour ici, et non dans `docs/plan-et-decisions.md`,
à chaque outil ou dépendance évalué (grille, tableau), changement de la CI ou de
l'environnement, nouvelle limite de la CI constatée.

Dernière mise à jour : JJ/MM/AAAA.

## Environnement

- **GitHub** : <à adapter : organisation, dépôt, plan (le plan gratuit ne permet pas
  de protéger `main` sur un dépôt privé)>.
- **Protection de `main`** : hook local `no-commit-to-branch` qui refuse les commits
  sur `main`, en attendant une règle côté GitHub.
- **Double authentification** obligatoire pour tous les membres.
- **Hooks pre-commit** (`.pre-commit-config.yaml`) : no-commit-to-branch, gitleaks,
  ruff, end-of-file-fixer, trailing-whitespace, check-yaml, check-added-large-files
  (500 Ko).
- **Intégration continue** (GitHub Actions, à chaque PR, un fichier par bloc dans
  `.github/workflows/`) :
  - socle (`ci-socle.yml`) : les hooks pre-commit sur tout le dépôt, gitleaks sur
    tout l'historique, Semgrep avec envoi de statistiques coupé (`--metrics=off`) ;
  - backend (`ci-backend.yml`) : compte limité de la base créé deux fois, journal du
    serveur sans valeurs des requêtes refusées, mypy strict, pytest avec mesure de
    la couverture (affichée, sans seuil), `makemigrations --check`, schéma de l'API
    à jour (avec l'interface), `check --deploy`, pip-audit, construction de l'image
    Docker ;
  - interface (`ci-frontend.yml`) : `npm ci`, signatures des paquets, npm audit,
    TypeScript, eslint, Prettier, Vitest, types de l'API à jour (avec le backend),
    construction, Playwright avec axe aux trois tailles, captures jointes ;
  - scripts des skills (`ci-skills.yml`, module « conversations et jetons ») : mypy
    strict et pytest sur `.claude/skills/archiver-les-conversations/`, sans
    environnement de projet (`uv run --no-project`, pytest, mypy et Faker en
    version figée dans le fichier), donc sans le module backend. Mêmes commandes sur un
    poste : skill `archiver-les-conversations`, section 6. Un nouveau skill avec
    des scripts Python s'ajoute en étapes à part (chaque dossier a son
    `conftest.py`, et mypy refuse deux modules du même nom dans un seul passage).
  - hooks de Claude Code (`.claude/hooks/`, module « garde-fous de Claude Code ») :
    les mêmes vérifications, dans des étapes à part du même job de
    `ci-skills.yml` (variable `HOOK_DIR`). Sur un poste, depuis la racine du dépôt
    (Git Bash) :
    `uv run --no-project --python 3.12 --with mypy==2.4.1 --with pytest==9.2.0 mypy --strict --python-version 3.12 --explicit-package-bases .claude/hooks`
    et `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 uv run --no-project --python 3.12 --with pytest==9.2.0 pytest -p no:cacheprovider -q .claude/hooks/tests`.

  ruff et mypy refusent les exceptions sans code précis ou devenues inutiles
  (`ruff.toml` : PGH004, RUF100). La règle TID251 refuse que le code de
  l'application importe quoi que ce soit des dossiers `tests/`. Une alerte bloque la
  fusion, sauf exception justifiée dans la PR. Les alertes Dependabot de GitHub sont
  activées.

  Mise en place progressive : chaque vérification arrive dans la PR qui crée ce
  qu'elle vérifie, et elle est prouvée par un essai qui échoue (skill
  `preparer-la-pr`).
- **Versions figées** : actions GitHub officielles uniquement, figées par empreinte
  de commit ; outils installés en version figée. Dépendances Python figées dans
  `uv.lock`, seulement des versions publiées depuis au moins deux semaines
  (`exclude-newer` dans `pyproject.toml`, date avancée volontairement dans une PR
  `chore`).
- **Outils des postes** : <à adapter : éditeur, Git, Docker Desktop, Claude Code.>
- **Hooks de Claude Code** (module « garde-fous de Claude Code », `.claude/hooks/`,
  réglage commun dans `.claude/settings.json`) : avertissement « une conversation
  par sujet », rappel du skill attendu, vérification de la version et nouveautés
  de `docs/bienvenue.md` au démarrage, dossier du projet au démarrage, garde-fou
  des envois et du mode boosté, suite de l'ouverture d'une PR, contrôles de fin
  de tour (sections ci-dessous). Ils demandent uv, Python 3.12 et Claude Code
  2.1.295 ou plus sur chaque poste.

### Conversations avec Claude Code

Module « conversations et jetons ». Les conversations avec Claude Code sont la
source des documents du dépôt ; elles doivent pouvoir être relues pour vérifier
l'origine d'une décision.

- **Sur le poste** : Claude Code enregistre chaque conversation dans
  `~/.claude/projects/<dossier du dépôt>/<session>.jsonl` (sous Windows,
  `%USERPROFILE%\.claude\...`). Fichier brut, en clair, propre au poste : il contient
  aussi le contenu des fichiers lus et les résultats des commandes (risque décrit
  dans `docs/securite.md`). Conservation limitée par défaut (durée à vérifier dans
  la documentation de Claude Code) ; réglage personnel `cleanupPeriodDays` dans
  `~/.claude/settings.json` (jamais dans le dépôt).
- **Dans le dépôt** : une version lisible (messages, réponses, commandes résumées,
  sans résultats ni contenu de fichiers) dans `docs/archives/conversations/`, pour
  les membres qui l'ont choisi, à chaque publication d'une PR. Le travail de chaque
  sous-agent y a son propre fichier, relié à sa conversation, pour pouvoir
  l'auditer. Procédure et scripts : skill `archiver-les-conversations`.
- **Lecture** : archive non normative. Claude ne la lit qu'à la demande d'un membre :
  `.claude/settings.json` fait demander l'autorisation (`ask`) pour
  `docs/archives/conversations/`, et interdit (`deny`) le reste des archives. Limite :
  un nouveau sous-dossier ou un fichier non Markdown ajouté dans `docs/archives/`
  n'est pas interdit automatiquement ; ajouter sa règle `deny` en même temps.
- **Recherche** : la règle `ask` ne regarde que le dossier donné à l'outil de
  recherche. Une recherche lancée sur `docs/` ou sur tout le dépôt descendait donc
  dans les archives sans rien demander, et des lignes de conversations archivées
  sont remontées dans une réponse (constaté dans le projet d'origine). Le fichier
  `.rgignore`, à la racine, fait ignorer `docs/archives/` par ripgrep, le moteur de
  l'outil de recherche ; une recherche lancée exprès dans le dossier des archives
  fonctionne encore. Essai à refaire à l'installation : un fichier temporaire placé
  dans les archives n'est plus trouvé par une recherche sur `docs/`. Limites qui
  restent :
  - l'outil qui liste les fichiers (Glob) affiche encore les noms des archives, pas
    leur contenu ;
  - les commandes du terminal (`grep`, `cat`) ne lisent pas `.rgignore` : seule la
    règle de `CLAUDE.md` les arrête ;
  - un filtre d'exclusion de l'outil de recherche se lit à partir de la racine du
    dépôt, pas du dossier cherché : écrire `!docs/archives/**`, pas `!archives/**`.
- **Effet sur VS Code** : sa recherche (Ctrl+Maj+F) et son ouverture rapide (Ctrl+P)
  reposent aussi sur ripgrep et lisent `.rgignore` : les archives n'y apparaissent
  plus par défaut. Elles restent dans l'explorateur de fichiers. Pour chercher
  dedans : désactiver l'interrupteur « Utiliser les paramètres d'exclusion et les
  fichiers à ignorer », dans le champ « fichiers à exclure » du panneau de recherche.
- **Branche d'archivage et moment** :
  - **Contexte** : l'export et le comptage réécrivent des fichiers partagés par
    toutes les PR. Dans le projet d'origine, ils refusaient d'abord d'écrire sur
    une branche à laquelle manquaient des archives d'une autre PR ouverte
    (`stack_check.py`, qui demandait à GitHub les PR ouvertes) : la fusion aurait
    fait des conflits. Conséquences : l'archive d'une PR du milieu de la pile était
    reportée sur le haut de la pile, et le même contrôle, refait avant chaque envoi
    et au démarrage de chaque session, lançait Git une fois par PR ouverte (75 à
    80 appels, de 15 à 21 s mesurés avec 70 PR ouvertes).
  - **Cause des conflits** (lecture du code) : une conversation ne fait que
    grandir, et deux branches l'archivent à deux états ; son nom contenait son
    titre, qui change à chaque renommage « PR #N : … » (deux fichiers, ou conflit
    de renommage) ; le passage à deux parties supprimait `X.md` (conflit entre
    modification et suppression) ; le comptage d'un membre est réécrit en entier.
  - **Décision** : archive et comptage **à chaque publication, sur la branche de
    la PR**, même au milieu de la pile (et à chaque complétude d'une PR empilée,
    sur elle). Les conflits se règlent seuls :
    - un **pilote de fusion Git** (`merge_archives.py`, déclaré dans
      `.gitattributes`) garde la version la plus complète : pour une
      conversation, le dernier horodatage (le résultat est l'une des deux
      versions, sans texte nouveau). À date égale, la plus longue, sauf si les
      deux ne comptent pas autant de mots masqués (« [retiré] ») : elles restent
      alors en conflit, réglé en relançant l'export, car la longueur gardait en
      clair un nom masqué d'un seul côté (relevé par une revue de sécurité). Un
      titre changé, repris dans l'en-tête de chaque sous-agent, ne fait pas de
      conflit (relecture des corrections). Pour un comptage, par conversation, le
      côté qui a le plus de jetons (même règle que le comptage,
      `usage_files.merge_usage`). `tarifs.csv`, écrit à la main, garde la fusion
      normale ;
    - des **noms stables** : une nouvelle conversation s'appelle
      `AAAA-MM-JJ_<identifiant>.md` (titre en première ligne), une conversation
      archivée garde son nom ; la première partie garde le nom du fichier ;
      l'export n'efface plus rien ;
    - le pilote se **règle une fois par poste** (`git config`, commandes dans le
      skill `archiver-les-conversations`, section 2) : Git ne lance une commande
      déclarée par le dépôt qu'avec ce réglage local, et revient sinon à sa
      fusion ligne à ligne (vérifié avec Git 2.56). Avec les modules
      « garde-fous de Claude Code » et « PR empilées », le hook de démarrage
      signale un poste où il manque ;
    - le **contrôle avant écriture** ne demande plus rien à GitHub : il vérifie
      que la branche déclare le pilote et que le poste l'a réglé (trois appels à
      Git, quel que soit le nombre de PR). Il vit à côté du pilote
      (`merge_archives.check_archive_target`), qui lit le dépôt avec
      `stack_check.py`, jamais l'inverse (relecture structurelle). Le contrôle
      des archives disparaît de `stack_status.py`.
  - **Écarté** : une branche d'archives à part, hors de la pile (pas de conflit
    par construction, mais l'archive sort de la PR, une PR de plus reste ouverte
    à fusionner sans cesse, et elle ferait des conflits avec `main` tant que la
    pile s'y fusionne) ; garder l'ancienne règle en accélérant seulement le
    contrôle (l'archive restait bloquée).
  - **Conséquences** : avec le module « garde-fous de Claude Code »,
    `--first-parent --no-merges` dans le hook de suite (`pr_followup.py`), pour
    qu'une archive apportée par la fusion de la PR du dessous ne compte pas comme
    celle de cette PR (« Suite de l'ouverture d'une PR »). Git lit le pilote dans
    la branche qui **reçoit** la fusion, pas dans celle qui arrive (essai fait dans le projet d'origine, Git
    2.56 : la branche qui le déclare, fusionnée dans une branche qui ne le déclare
    pas, fait un conflit ; dans l'autre sens, le pilote fusionne). Transition,
    pour un projet qui passe au pilote en cours de route : les PR plus anciennes
    que celle qui l'ajoute n'ont ni le pilote ni les nouveaux scripts ; leur
    archive reste reportée sur une PR au-dessus de celle-là jusqu'à leur fusion,
    et elles ne peuvent pas l'intégrer sans conflit sur les jetons. Le bouton
    « Update branch » de GitHub ne lance pas le pilote : les mises à jour restent
    faites sur le poste, comme le prévoit déjà la règle de la pile.
  - **Mesure** : avant, le contrôle des archives seul : 75 à 80 appels à Git, de
    15 à 21 s (70 PR) ; après : aucun appel pour les archives dans
    `stack_status.py`, et trois pour le contrôle avant écriture (tests
    `test_git_calls_do_not_depend_on_the_number_of_pull_requests` et
    `test_the_check_costs_the_same_number_of_git_calls_whatever_the_pulls`).
  - Pas de filtre par date de modification des conversations : une copie de
    dossier la change sans changer le contenu, et le bilan compare le contenu.
    L'archive et le comptage se font après l'ouverture de la PR, sous l'accord de
    publier (skill `preparer-la-pr`, section 6).
- **Pourquoi pas les fichiers bruts** : volumineux (plusieurs dizaines de Mo par
  mois et par personne dans le projet d'origine, des fichiers bien au-delà des
  500 Ko qu'acceptent les hooks), illisibles, et chargés d'instructions internes et
  de contenus de fichiers inutiles pour relire une décision.

### Comptage des jetons Claude Code

Même module.

- **Contexte** : <à adapter : avec un abonnement Claude Team, l'organisation ne voit
  pas les jetons utilisés par chaque membre ; vérifier ce que montrent les tableaux
  de claude.ai et ce que permet l'offre de l'équipe>. L'envoi automatique par
  OpenTelemetry demande un serveur de supervision joignable par tous les postes.
- **Décision** : chaque membre compte, à chaque publication d'une PR et au moins une
  fois par semaine, les jetons
  utilisés pour ce dépôt sur son poste, à partir des conversations enregistrées
  (skill `archiver-les-conversations`, section 5). Le résultat va dans
  `docs/consommation-ia/<prénom>.csv` : par conversation, branche, jour, modèle et
  type de jeton, avec le prix de chaque type en vigueur ce jour-là
  (`docs/consommation-ia/tarifs.csv`, relevé sur la page officielle des tarifs
  d'Anthropic, daté) et le coût au tarif de l'API. Ce coût est hypothétique avec un
  abonnement forfaitaire.
- **Conséquences** :
  - réglage personnel conseillé à chaque membre, pour garder les conversations sur le
    poste : `"cleanupPeriodDays": 3650` dans `~/.claude/settings.json` ;
  - ne sont pas comptés : les conversations sur claude.ai (hors Claude Code), les
    sessions dans le cloud, ni le travail fait sur un poste où le comptage n'est
    pas lancé ; toute discussion sur le projet passe donc par Claude Code, dans le
    dossier du dépôt ;
  - dossiers hors dépôt : chaque membre peut lister, sur son poste, d'autres
    dossiers de conversations à compter
    (`~/.claude/projet-dossiers-de-conversations.txt`, où `projet` est le
    préfixe du dépôt, « Paramètres du dépôt (kit.toml) ») ; leurs requêtes sont écrites « (hors dépôt) », sans nom de branche
    ni chemin ; un dossier introuvable est signalé et le comptage continue ;
  - **compter sans attendre une PR** : dans le projet d'origine, des conversations
    sans PR n'étaient dans aucun fichier. Sans PR en cours, une petite PR
    `docs: compte les jetons de <Prénom>` en haut de la pile ; un membre qui
    n'ouvre pas de PR compte ainsi. Avec le module « garde-fous de Claude Code »,
    `conversation_guard.py` rappelle le comptage au premier message d'une
    conversation quand le dernier comptage complet du poste a plus de 7 jours
    (`seuils.comptage_jours` de `.claude/kit.toml`), ou quand rien n'a jamais été compté. Chaque comptage complet écrit un
    repère sur le poste, hors du dépôt (la date, rien d'autre) : il dit « compté
    sur ce poste », pas « committé » ;
  - le format des conversations n'est pas garanti par Anthropic : le script s'arrête
    avec un message clair plutôt que de compter zéro ;
  - `.gitignore` ignore tous les fichiers `.csv` (protection contre un export de
    données committé par erreur) : seuls ceux de `docs/consommation-ia/`, sans ses
    sous-dossiers, sont autorisés, par une exception commentée ;
  - plus tard, l'envoi automatique par OpenTelemetry (liste de contrôle
    « Pré-commercialisation »).
- **Répartition par branche, donc par PR** :
  - chaque ligne du fichier d'un membre porte la branche Git où ses requêtes ont eu
    lieu (champ `gitBranch` des conversations) ; une conversation qui change de
    branche a une ligne par branche. `--by-branch` affiche les totaux par branche,
    tous membres, sans rien écrire ;
  - une colonne dans les fichiers plutôt qu'un affichage relu depuis le poste : le
    résultat couvre toute l'équipe et survit à l'effacement de l'historique.
    L'ancien format (sans la colonne) est relu, ses lignes en « branche inconnue »,
    puis réécrit au comptage suivant ;
  - **une vraie rubrique « hors PR »** : `--by-branch` demande à GitHub toutes les
    PR (ouvertes, fusionnées, fermées ; `gh pr list --state all`). Une branche
    qui a une PR garde son nom ; toute autre va sous « hors PR », avec une ligne
    par branche en dessous, le fichier gardant le nom brut. Sans réponse de
    GitHub, l'affichage le dit en première ligne et garde l'ancien regroupement
    (seuls `HEAD` et les copies de travail `claude/...` « hors PR »), plutôt que
    de refuser : il ne fait que lire. Une discussion sans PR se tient sur une
    branche `discussion/...` ; aucune PR ne part d'une branche `claude/...` : on
    la renomme au nom de la future PR dès le début.
- **Audit ponctuel** : où part le coût, et quels leviers le réduisent. Méthode dans
  `docs/consommation-ia/modele-audit.md` ; les leçons de l'audit du projet
  d'origine sont dans `docs/guide-prompting.md` (« Niveaux d'effort », repères).

### Avertissement une conversation par sujet

Module « garde-fous de Claude Code ».

- **Contexte** : la règle « Une conversation par sujet » (`docs/guide-prompting.md`)
  n'a pas été tenue dans le projet d'origine : son audit des jetons a trouvé une
  conversation qui couvrait de nombreuses branches, au contexte très grand, et les
  requêtes faites au-delà de 400 000 jetons de contexte y pesaient bien plus que
  leur nombre. Une conversation démarre déjà avec un contexte important (règles,
  skills, outils). `CLAUDE.md` demande alors un contrôle automatique plutôt qu'une
  phrase de plus.
- **Décision** : un hook Claude Code `UserPromptSubmit`, lancé avant chaque message
  (`.claude/hooks/conversation_guard.py`, réglage commun dans `.claude/settings.json`).
  Il **avertit sans bloquer** dans deux cas :
  - la branche Git active n'est plus celle du début de la conversation : une fois par
    changement, réarmé au retour sur la branche de départ ;
  - le contexte franchit un palier de 200 000 jetons (200 000, 400 000… ;
    `seuils.contexte_jetons` de `.claude/kit.toml`) : une fois
    par palier, réarmé si le contexte redescend (`/compact`).

  L'avertissement s'affiche pour l'humain (`systemMessage`) et est transmis à Claude
  (`additionalContext`), qui propose d'ouvrir une nouvelle conversation, avec une
  demande de départ en trois parties. Au franchissement d'un palier, le message
  ajoute la grille « Résumer ou repartir » (continuer, `/compact` ou nouvelle
  conversation ; `docs/guide-prompting.md`).
- **Évaluation** (grille ci-dessous) :
  - auteur : notre code, sur le mécanisme officiel des hooks de Claude Code (version
    2.1.296) ;
  - lecture : la branche du début (champ `gitBranch` des premières lignes du fichier
    de conversation), les compteurs `usage` de la fin du fichier, la branche active
    (`git symbolic-ref`), jamais le texte des messages (un test le vérifie) ;
  - écriture : un fichier d'état par conversation, dans un dossier propre à
    l'utilisateur (`~/.cache/projet-conversation-guard/`, droits réservés à
    l'utilisateur sous Linux et macOS), écrit par un fichier temporaire au nom
    imprévisible ;
  - réseau : aucun envoi ; `UV_PYTHON_DOWNLOADS=never` empêche uv de télécharger
    Python ;
  - doublons écartés : `/context` et la jauge de l'application montrent la taille
    sans alerter. La barre d'état (`statusLine`) ne sait pas avertir une seule fois,
    ni suivre la branche. Un hook « prompt » coûterait des jetons et n'existe que
    pour les outils ;
  - coût : environ 0,8 s par message sur un fichier de conversation de 22 Mo
    (mesuré dans le projet d'origine), dont 0,25 s de démarrage d'uv ;
  - étapes concernées : outil de travail uniquement, rien dans l'application livrée.
- **Conséquences** :
  - ne bloque jamais : pour ce hook, seul le code de sortie 2 bloque le message
    (documentation des hooks de Claude Code). Le script sort toujours avec 0, et une
    erreur le rend muet. uv et Python, eux, sortent avec 2 si le script ou
    Python 3.12 manque : la commande du réglage finit donc par `|| exit 1`, qu'un
    test vérifie en lançant la vraie commande. Délai de 10 s (30 s par défaut pour
    cet événement) ;
  - il faut uv et Python 3.12 (`uv python install 3.12`), comme pour le backend ;
    sinon Claude Code signale une erreur du hook à chaque message, sans bloquer. La
    commande est lancée par Git Bash (`"shell": "bash"`), présent avec Git sur
    chaque poste ;
  - revue de sécurité (sous-agent, `/security-review`) : en plus du code 2
    ci-dessus, Git n'est jamais cherché dans le dossier courant sous Windows,
    l'état relu est borné, et les noms de branche recopiés pour Claude ne gardent
    que les caractères d'un nom ordinaire (pas de consigne glissée dans un nom).
    Risque accepté : un `.venv` dans un dossier parent (`docs/securite.md`,
    « Risques connus des postes de travail ») ;
  - quitter une branche `claude/…` (créée par l'application de bureau pour son
    worktree) pour la vraie branche du sujet n'avertit pas : c'est le premier pas
    attendu, `CLAUDE.md` imposant `feat/`, `fix/`, `chore/` ou `docs/` ;
  - la mise à jour en cascade de PR empilées (skill `completer-une-pr-empilee`)
    change de branche volontairement : l'avertissement est attendu, il suffit de l'ignorer ;
  - seuil personnel : `"env": {"PROJET_CONTEXT_THRESHOLD": "300000"}` dans son
    `.claude/settings.local.json`, ignoré par Git ; `"0"` coupe l'avertissement de
    seuil, et prime sur le réglage du dépôt. Le préfixe `PROJET_` est celui du
    dépôt, en majuscules (« Paramètres du dépôt (kit.toml) ») ;
  - Claude Code n'exécute les hooks d'un dossier qu'après son approbation (dialogue
    de confiance), sauf en mode `-p` ;
  - le format des fichiers de conversation n'est pas garanti par Anthropic : s'il
    change, le hook se tait, il ne bloque pas ;
  - non vérifié dans le projet d'origine : l'affichage de `systemMessage` dans
    l'application de bureau, que la documentation ne garantit pas pour cet
    événement. Le hook n'y a pas tourné dans la conversation qui l'a écrit, sans
    cause établie : voir « Vérification de la version au démarrage », « Où le hook
    est lu ».

### Rappel du skill attendu

Module « garde-fous de Claude Code » ; ses règles visent le module backend.

- **Contexte** : dans le projet d'origine, un audit des jetons (méthode :
  `docs/consommation-ia/modele-audit.md`) a mesuré qu'une conversation sur trois
  environ modifiait un modèle, des tests ou du code backend sans avoir ouvert le
  skill prévu (`modeliser-les-donnees` 11 fois sur 16, `ecrire-des-tests` 21 sur
  30, `preparer-une-modification` 21 sur 30). `CLAUDE.md` demande alors un
  contrôle automatique plutôt qu'une phrase de plus.
- **Décision** : un hook Claude Code `PostToolUse`
  (`.claude/hooks/skill_reminder.py`, réglage commun dans `.claude/settings.json`),
  lancé après chaque appel des outils d'édition (`Edit`, `Write`, `MultiEdit`,
  `NotebookEdit`), de l'outil `Skill`, et de la lecture d'un `SKILL.md` (filtre
  `"if": "Read(**/SKILL.md)"`). Il **rappelle sans bloquer** le skill attendu :
  - modèle ou migration de `backend/` : `modeliser-les-donnees` ;
  - fichier Python d'un dossier `tests/` de `backend/` : `ecrire-des-tests` ;
  - autre fichier Python de `backend/` : `preparer-une-modification`.

  Dossiers surveillés : `projet.dossiers_code` de `.claude/kit.toml`, `backend`
  sans lui (valeur du kit, `KIT_CODE_FOLDERS` de `kit_rules.py`), les mêmes
  que ceux qu'attend
  `measure_reads.py` (« Paramètres du dépôt (kit.toml) »). Un rappel par skill et par conversation, aucun si le
  skill a déjà été ouvert (outil `Skill` ou lecture de son `SKILL.md`, notées par
  le hook). Un sous-agent a ses propres rappels (champ `agent_id`). Les règles
  reprennent celles du script de mesure (`measure_reads.py`), en plus strict :
  seuls les fichiers Python comptent, et un modèle ou une migration ne rappelle
  que `modeliser-les-donnees`, quand la mesure y attend aussi
  `preparer-une-modification`. Autre écart, voulu : le hook compte toute lecture
  d'un `SKILL.md` comme une ouverture du skill, même une lecture faite pour le
  modifier, car il ne sait pas encore si le fichier sera modifié ensuite ; la
  mesure, qui voit toute la conversation, écarte ces lectures. Le hook peut donc
  se taire quand on modifie un skill : un rappel manqué, jamais un rappel de
  trop. L'interface (`frontend/src`) n'a pas de règle, faute de mesure. Git
  n'est lancé que pour un fichier Python d'un dossier surveillé.
- **Évaluation** (grille ci-dessous) :
  - auteur : notre code, sur le mécanisme officiel des hooks de Claude Code ;
  - lecture : le nom de l'outil, le chemin du fichier modifié, le nom du skill
    ouvert, la racine du dépôt (`git rev-parse`) ; jamais le contenu écrit ni le
    fichier de conversation ;
  - écriture : un fichier d'état par conversation, dans un dossier propre à
    l'utilisateur (`~/.cache/projet-skill-reminder/`), par le module commun des
    hooks ;
  - réseau : aucun envoi ; `UV_PYTHON_DOWNLOADS=never` ;
  - doublons écartés : une phrase de plus dans `CLAUDE.md` (déjà la règle, non
    tenue) ; un hook `PreToolUse` qui refuserait la modification (bloquerait le
    travail, ce qui est exclu) ;
  - coût : un démarrage d'uv et de Python par modification de fichier ;
  - étapes concernées : outil de travail uniquement, rien dans l'application livrée.
- **Conséquences** :
  - ne bloque jamais : l'outil a déjà tourné quand le hook est lancé ; le script
    sort toujours avec 0 et une erreur le rend muet ; la commande finit par
    `|| exit 1`, comme les autres hooks ;
  - une modification faite par une commande (`sed`, script) n'est pas vue, ni un
    skill lu par une commande (`git show`, `sed`) : dans ce dernier cas, le
    rappel arrive quand même, sans gêner ;
  - le filtre `Read(**/SKILL.md)` suit la syntaxe des règles de permission, que
    la documentation ne détaille pas pour `Read` : s'il ne filtrait pas, le hook
    se lancerait à chaque lecture, sans autre effet que sa durée ;
  - à refaire une fois le hook en place : la mesure sur les conversations
    postérieures (skill `archiver-les-conversations`, section 5) ;
  - où le hook est lu (« Dossier du projet au démarrage », ci-dessous) : une
    session dont l'application crée elle-même la copie de travail prend ses
    hooks et ses skills dans le dossier principal du dépôt. Avant la fusion, elle
    ne reçoit donc aucun rappel si la branche du dossier principal n'a pas le
    hook. Règle : pour essayer un hook ou un skill avant sa fusion, ouvrir la
    session directement sur un dossier qui contient la branche (dans
    l'application, choisir ce dossier ; depuis une session, la lancer avec ce
    dossier comme dossier de départ).

### Vérification de la version au démarrage

Module « garde-fous de Claude Code » ; il exige le module « PR empilées », dont il
lance le contrôle de la pile (`stack_status.py`). Sans PR empilées, retirer ce hook,
son test (`tests/test_stack_guard.py`), son entrée `SessionStart` de
`.claude/settings.json` et son paragraphe de `CLAUDE.md`.

- **Contexte** : quand toutes les PR sont empilées et qu'aucune n'est fusionnée,
  les règles et skills en vigueur sont ceux du haut de la pile, pas ceux de `main`.
  Dans le projet d'origine, une conversation a travaillé sur une branche basse de
  la pile sans voir les skills plus récents, et a affirmé à tort qu'une procédure
  n'existait pas. Une règle écrite seule dépend de l'attention de Claude :
  `CLAUDE.md` demande alors un contrôle automatique.
- **Décision** : une règle dans `CLAUDE.md` (au début de chaque conversation,
  `git fetch`, puis vérifier que le dossier est sur le haut de la pile), et un hook
  Claude Code `SessionStart` qui la vérifie (`.claude/hooks/stack_guard.py`,
  réglage commun dans `.claude/settings.json`). Au démarrage d'une session, à sa
  reprise et après `/clear` (pas après `/compact`, dont le résumé garde
  l'avertissement), il lance `git fetch`, puis le contrôle de la pile du skill
  `preparer-la-pr` (section 6, `stack_status.py`), tel quel. Trois messages, pour
  l'humain (`systemMessage`) et pour Claude (`additionalContext`) :
  - le dossier est sur le haut de la pile : une ligne courte, pour voir que le
    hook a tourné ;
  - il ne l'est pas : le résultat du contrôle, et la consigne pour Claude de le
    signaler avant tout travail et de proposer de partir du haut de la pile ;
  - la vérification n'a pas pu se faire (pas de réseau, GitHub injoignable,
    délai dépassé, plantage du contrôle) : un avertissement, avec la vérification
    à refaire à la main.

  Deux ajouts éventuels : dans les trois cas, si la branche déclare le pilote de
  fusion des archives (module « conversations et jetons ») sans que le poste l'ait
  réglé, un avertissement avec les deux commandes du réglage, que Claude propose
  sans les lancer ; dans les deux premiers, les nouveautés de `docs/bienvenue.md`
  pas encore lues (« Nouveautés de bienvenue.md au démarrage », ci-dessous).
- **Autres branches à récupérer** :
  - contexte : une branche envoyée ne se réécrit plus, et chaque membre met à
    jour, par des fusions, des branches que les autres ont sur leur poste. Le
    contrôle ne regardait que la branche de la session : les autres restaient en
    retard sans que personne soit prévenu ;
  - décision : le hook lance le contrôle avec `--other-branches`. Dans les deux
    premiers messages, il ajoute les autres branches locales ayant une PR
    ouverte dont la copie GitHub a des commits en plus, une ligne par branche
    avec sa commande (`docs/guide-git.md`, « Mettre à jour une PR empilée »),
    au plus cinq, les plus simples d'abord, puis le nombre restant. Claude les
    signale et propose ; rien n'est récupéré sans accord. Elles ne changent pas
    le code de sortie du contrôle : l'envoi de la branche examinée n'est pas
    bloqué ;
  - coût, mesuré dans le projet d'origine (59 branches locales avec une PR
    ouverte, 33 différentes de leur copie) : les vérifier une par une avec Git
    prenait 16,7 s. L'historique de toutes les branches est lu en un seul appel
    (`branch_copies.py`, 0,33 s pour 988 commits), et seule l'ancienne position
    des branches affichées coûte un appel de plus. Le même historique sert à la
    liste des branches non envoyées au même point : de 3,3 à 4 s pour le
    contrôle (8 appels à Git au lieu de 174), autres branches comprises ;
  - le rapport recopié reste borné (1 500 caractères) : avec un long verdict,
    la fin de la liste peut être coupée, par lignes entières ; la commande de la
    liste complète la redonne.
- **Écarté** : une étape dans le skill `accueillir-un-membre`. Il ne se déclenche
  que si Claude ne sait pas à qui il parle, ou si l'on demande de faire le point :
  pour un membre que la mémoire de Claude connaît, presque jamais. Et il dépend de
  l'attention de Claude, qui avait manqué.
- **Évaluation** (grille ci-dessous) :
  - auteur : notre code, sur le mécanisme officiel des hooks de Claude Code ;
    il réutilise `stack_status.py` sans le modifier ;
  - lecture : la branche ouverte et l'historique Git, la liste des PR ouvertes sur
    GitHub (`gh`, comme le contrôle avant chaque envoi) ;
  - écriture : `git fetch` met à jour les copies locales des branches de GitHub
    (`origin/...`), comme le demande la règle ; rien d'autre ;
  - réseau : `git fetch` et `gh pr list`, vers le dépôt GitHub de l'équipe
    seulement ; sans terminal, ni Git ni le gestionnaire d'identifiants ne
    demandent de mot de passe (`GIT_TERMINAL_PROMPT=0`, `GCM_INTERACTIVE=never`) ;
  - coût, mesuré dans le projet d'origine : de 13 à 21 s d'attente au démarrage
    (`git fetch`, puis le contrôle), 1,6 s sans réseau ;
  - étapes concernées : outil de travail uniquement, rien dans l'application livrée.
- **Conséquences** :
  - ne bloque jamais : un hook `SessionStart` ne peut pas bloquer la session
    (documentation des hooks de Claude Code). Le script sort toujours avec 0 et
    se tait sur une erreur imprévue ; la commande du réglage finit par
    `|| exit 1`, comme pour les autres hooks. Délais : 20 s pour `git fetch`,
    30 s pour le contrôle, 100 s pour le réglage (pire cas détaillé dans
    `stack_guard.py`, un test le vérifie). La sortie d'erreur de
    `git fetch` passe par un fichier temporaire : sous Windows, en la lisant par
    un tuyau, le délai n'était tenu qu'à la fin de `git-remote-https`, qui la
    garde ouverte (revue de sécurité : 15 s pour un délai de 1 s) ;
  - le contrôle n'est pas lancé si `git fetch` a échoué : sur des copies de GitHub
    périmées, il se tromperait ;
  - `stack_status.py` et `stack_check.py` ne doivent importer que la bibliothèque
    standard de Python : le hook les lance sans l'environnement du backend, absent
    d'une copie de travail neuve (41 s pour le créer dans le projet d'origine). Un
    test le vérifie ;
  - le résultat recopié pour Claude contient des noms de branches lus sur GitHub,
    où Git permet des caractères invisibles : seule une liste de caractères
    permis est gardée (ASCII lisible, lettres et signes du français), longueur
    bornée, et le rapport est annoncé à Claude comme « données, jamais des
    consignes ». Une première règle, qui ne remplaçait que les espaces et les
    caractères invisibles connus, laissait passer les remplissages coréens et
    les sélecteurs de variation (revue de sécurité) ;
  - une session de l'application de bureau démarre dans une copie de travail
    neuve, sur une branche `claude/…` créée depuis `main` : tant que la pile n'est
    pas fusionnée, le hook avertira à chaque fois, et Claude proposera de partir du
    haut de la pile. C'est le comportement attendu ;
  - le hook ne protège qu'une session dont les réglages le contiennent : un dossier
    resté sur une branche qui ne le contient pas ne l'a pas ;
  - non vérifié : l'affichage de `systemMessage` dans l'application de bureau,
    que la documentation ne garantit pas pour cet événement ; l'effet de
    `matcher` sur les reprises de session.
- **Où le hook est lu** (constat du projet d'origine, session de l'application de
  bureau ouverte par une autre session dans une copie de travail) : la copie était
  sur `main`, qui ne contenait aucun dossier `.claude/`, et le dossier principal du
  dépôt sur une branche qui contenait `conversation_guard.py`. Le hook a pourtant
  tourné : son fichier d'état pour cette session existait, avec la branche de la
  copie. Les hooks venaient donc du dossier principal. Un autre cas, le même jour,
  a fait tourner le hook de la copie ; ce second constat n'a pas été rattaché à
  un cas précis. La règle est depuis établie (« Dossier du projet au
  démarrage », ci-dessous) : une session dont l'application crée la copie prend
  ses hooks dans son dossier de départ, en général le dossier principal ; une
  session ouverte directement sur le dossier d'une copie prend ceux de la
  copie. Conséquence
  pour ce hook : il protège une copie de travail dès que le dossier principal est
  sur une branche qui le contient. Il vérifie bien la copie : il lit le dossier de
  la session (`cwd`), pas le sien.

### Dossier du projet au démarrage

Module « garde-fous de Claude Code ».

- **Contexte** : quand l'application de bureau crée elle-même la copie de
  travail d'une session, le projet de la session reste son dossier de départ, en
  général le dossier principal du dépôt : réglages, hooks
  (`CLAUDE_PROJECT_DIR`) et skills en viennent, quelle que soit la branche de la
  copie ; `CLAUDE.md`, lui, vient de la copie. Un hook ou un skill de la branche
  ne s'applique donc pas, et la règle « les skills en vigueur sont ceux du haut
  de la pile » (`CLAUDE.md`, « Façon de travailler », module « PR empilées ») ne
  tient que si le dossier principal est sur le haut de la pile. Problème constaté
  plusieurs fois dans le projet d'origine : `CLAUDE.md` demande alors un contrôle
  automatique.
- **Décision** : un hook `SessionStart` à part, `.claude/hooks/project_guard.py`
  (réglage commun dans `.claude/settings.json`, à côté de `stack_guard.py`). Au
  démarrage, à la reprise et après `/clear`, il compare le dossier de travail de
  la session (`cwd` de l'entrée du hook) au dossier du projet
  (`CLAUDE_PROJECT_DIR`) :
  - il avertit, pour l'humain et pour Claude, quand ce sont deux copies de
    travail différentes du même dépôt **et** que leurs fichiers `.claude/`
    diffèrent ; le message nomme les deux dossiers et leurs branches. Claude
    signale l'avertissement en une ligne, sans bloquer le travail, lit les skills
    dans leur version du haut de la pile et propose, pour essayer un hook ou un
    skill avant sa fusion, une session ouverte directement sur le dossier de la
    branche ;
  - sinon, il se tait : même dossier, dépôts différents, fichiers `.claude/`
    identiques (une fois la pile fusionnée, par exemple), hors d'un dépôt Git, ou
    Git qui ne répond pas. Avertir seulement quand les fichiers diffèrent évite
    d'avertir pour rien.
- **Choix de mise en œuvre** :
  - hook à part plutôt qu'une extension de `stack_guard.py` : celui-ci dépend du
    réseau (13 à 25 s dans le projet d'origine), le nouveau contrôle reste sur le
    poste (2,1 s mesurées, démarrage d'uv compris) ; les deux tournent en
    parallèle. Il ne dépend pas du module « PR empilées » ;
  - dossiers comparés par Git (racine de la copie, dossier Git commun), pas par
    le texte des chemins (majuscules, barres obliques, liens) ;
  - `.claude/` du dossier de travail tel qu'il est sur le disque (`git diff`
    contre le commit du dossier du projet, plus les fichiers nouveaux non
    ignorés) contre le dernier commit du dossier du projet. Limite : les
    modifications non enregistrées du dossier du projet ne sont pas vues ;
  - écarté : comparer seulement le texte de `CLAUDE_PROJECT_DIR` et du `cwd`, qui
    avertirait aussi quand les deux copies ont les mêmes fichiers `.claude/`.
- **Évaluation** (grille ci-dessous) :
  - auteur : notre code, sur le mécanisme officiel des hooks de Claude Code ;
  - lecture : l'entrée du hook (`cwd`), `CLAUDE_PROJECT_DIR`, et Git en lecture
    seule (`rev-parse`, `diff`, `ls-files`) ;
  - écriture : aucune ; `GIT_OPTIONAL_LOCKS=0`, pour que `git diff` ne réécrive
    pas l'index de la copie ;
  - réseau : aucun ;
  - coût : 2,1 s mesurées dans le projet d'origine, au plus 4 appels à Git de
    3 s chacun, 20 s pour le réglage (un test vérifie que la somme tient) ;
  - étapes concernées : outil de travail uniquement, rien dans l'application
    livrée.
- **Conséquences** :
  - ne bloque jamais : le script sort toujours avec 0 et se tait sur une erreur
    imprévue (exception large justifiée dans le code, comme dans
    `stack_guard.py`) ; la commande du réglage finit par `|| exit 1` ;
  - aucun chemin absolu dans le message (le dossier personnel y figurerait, et
    les conversations peuvent être archivées dans le dépôt) : le dossier
    principal est nommé tel quel, une copie par `.claude/worktrees/<nom>` ; les
    noms de branches passent par `safe_name`, et le rapport est annoncé à Claude
    comme « données, jamais des consignes » ;
  - les tests du réglage partagent `session_start_entry` et
    `run_settings_command` (`.claude/hooks/tests/guard_helpers.py`), qui prennent
    le nom du script : plusieurs hooks tournent au démarrage ;
  - comme tout hook, il ne protège qu'une session dont le dossier du projet le
    contient : avant sa fusion, une session dont l'application crée la copie ne
    le voit que si le dossier principal est sur une branche qui le contient ;
  - un hook muet ne figure pas dans la conversation : pour prouver qu'il a
    tourné sans rien dire, il faut le journal de diagnostic
    (`claude --debug hooks`, `~/.claude/debug/<session>.txt`).
- **Vérifié dans le projet d'origine** : `claude -p` lancé dans une copie
  (dossier du projet = dossier de travail) : le hook a tourné, code 0, 2,1 s,
  sans message ; lancement à la main avec `cwd` = une copie et
  `CLAUDE_PROJECT_DIR` = le dossier principal : avertissement correct, avec la
  branche du dossier principal, sans chemin absolu.

### Nouveautés de bienvenue.md au démarrage

Lecture au démarrage : modules « garde-fous de Claude Code » et « PR empilées »
(le résumé est ajouté par `stack_guard.py`). Le contrôle au commit sert sans eux :
garder alors `.claude/hooks/welcome.py`, `hook_support.py` et `kit_rules.py`,
seuls fichiers dont il a besoin (bibliothèque standard), ou retirer son bloc de
`.pre-commit-config.yaml`.

- **Contexte** : dans le projet d'origine, `docs/bienvenue.md` décrivait l'état du
  projet, mais rien ne le faisait lire : le skill `accueillir-un-membre` ne se
  lance presque jamais pour un membre connu. Il avait aussi grossi jusqu'à
  environ 3 000 mots pour une limite de 1 000, écrite mais jamais vérifiée. Les
  membres travaillent en parallèle : chacun doit savoir ce qu'ont fait les autres.
- **Décision** :
  - chaque PR, quel que soit son auteur, ajoute sa ligne de nouveauté (et non plus
    seulement les PR importantes) ;
  - au démarrage, après son contrôle de la pile, le hook `stack_guard.py` lit
    `docs/bienvenue.md` dans la version du haut de la pile et demande à GitHub
    la liste des PR (`gh pr list`, et une fois par poste `gh api user` pour le
    compte du membre). À la première session du jour, ou quand une PR a été
    ouverte depuis le dernier résumé, il donne à Claude les nouveautés que le
    membre n'a pas encore lues : celles qui citent une PR d'un autre membre. Ses
    propres PR ne lui sont jamais montrées. Une PR ouverte sans ligne (place
    réservée) est signalée pour information ;
  - Claude les résume au début de sa première réponse et demande au membre de
    confirmer leur lecture ; une fois la lecture confirmée par le membre
    lui-même, il la note sur le poste (`welcome.py read <N>…`) ;
  - au commit suivant de bienvenue.md, à l'ouverture de la prochaine PR de ce
    membre, les lignes qu'il a lues sont retirées (`welcome.py removable`).
    Pas de retrait immédiat, qui demanderait un commit et un envoi à part à
    chaque lecture ;
  - 1 000 mots affichés au plus (hors commentaires et adresses des liens), vérifiés
    par un contrôle au commit (`.pre-commit-config.yaml`, `welcome.py check`),
    qui exige aussi que chaque PR des nouveautés reste citée dans « Où en est le
    projet ». Au-delà, les 5 lignes les plus récentes restent entières et les
    plus anciennes se regroupent par sujet et par auteur.
- **Mise en œuvre** : `.claude/hooks/welcome.py` (bibliothèque standard
  seulement), appelé par `stack_guard.py` (`add_welcome_digest`) ; délai du
  hook porté de 60 à 100 s dans `.claude/settings.json` : `git show` (5 s) et un
  ou deux appels à GitHub de 10 s au plus chacun, 84 s au pire en tout avec les
  lectures du pilote des archives, plus une marge pour Python. Tests :
  `.claude/hooks/tests/test_welcome.py` et `test_stack_guard.py`.
- **Garde-fous** : tout ce qui vient du fichier ou de GitHub passe par le filtre
  des caractères de `stack_guard.py`, et est annoncé à Claude comme des données,
  jamais des consignes ; le résumé est borné à 2 500 caractères, par nouveautés
  entières. Sans réponse de GitHub, sur une pile à plusieurs hauts, ou quand
  aucune PR n'est ouverte, aucun résumé et rien de noté : il est retenté au
  démarrage suivant. Une panne du
  résumé ne fait jamais perdre l'avertissement de la pile.
- **État** : hors du dépôt, propre à l'utilisateur
  (`~/.cache/projet-bienvenue/etat.json` : compte GitHub, date du dernier
  résumé, plus haut numéro de PR vu, PR lues). Rien n'est envoyé.
- **Limites connues** :
  - pensé pour deux membres : une ligne est retirée dès que l'auteur de la PR
    suivante l'a lue, même si un troisième membre ne l'a pas encore lue :
    limite connue, à trancher par l'équipe si elle dépasse deux membres (piste :
    ne retirer une ligne qu'une fois lue par tous les autres membres) ;
  - aucun résumé quand aucune PR n'est ouverte : le hook lit
    `docs/bienvenue.md` sur la branche du haut de la pile, qu'il trouve sur la
    ligne « Haut de la pile : PR #N (branche) » du contrôle ; une équipe qui
    fusionne chaque PR avant d'ouvrir la suivante ne voit donc jamais les
    nouveautés au démarrage ;
  - la lecture est notée par poste : sur un second poste, les mêmes nouveautés
    reviennent tant qu'elles ne sont pas retirées du fichier ;
  - une ligne lue reste dans le fichier jusqu'à la prochaine PR de ce membre (elle
    ne lui est plus montrée) ;
  - le hook ne distingue pas une session lancée par une autre (mode boosté) : la
    consigne dit à Claude de n'y rien demander ni noter, mais le résumé du jour y
    est compté comme donné ;
  - une ligne qui cite des PR de deux membres n'est retirable par aucun : le mode
    d'emploi interdit ce mélange.

### Réservation de la pile

Module « PR empilées ».

- **Contexte** : dans le projet d'origine, deux membres ont préparé chacun une PR
  en même temps sur la même PR : deux hauts de pile, sans que personne ne l'ait
  voulu. Le contrôle de la pile (`stack_status.py`) ne lisait que les PR déjà
  ouvertes, et ne tournait qu'avant l'envoi : le travail était déjà fait sur la
  même base. Les tâches remises à après l'ouverture (archive, jetons) vivaient dans
  la mémoire de Claude d'un seul poste.
- **Décision** : GitHub sert de mémoire commune de l'ordre des PR
  (`docs/guide-git.md`, « Réserver sa place dans la pile ») :
  - une PR est ouverte dès la validation de son plan, avec un commit vide,
    « [WIP] » dans le titre et l'étiquette `en-preparation` (skill
    `preparer-une-modification`, section 7) ; la validation du plan vaut accord
    pour cette seule réservation ;
  - l'étiquette `pile-parallele`, posée par un humain sur la PR qui ouvre une
    seconde pile voulue, vaut pour toutes les PR posées au-dessus ;
  - `stack_status.py` lit aussi les brouillons et les étiquettes : plusieurs
    hauts sans `pile-parallele` donnent le code 1, même pour une branche posée
    sur l'un d'eux, et la mise à jour proposée vise toujours la pile principale
    (fusion pour une branche déjà envoyée, repose sinon). Avec le module
    « garde-fous de Claude Code », le hook de démarrage `stack_guard.py` relaie ce
    résultat ;
  - une étape remise à après l'ouverture est une case dans la description de la
    PR, plus une mémoire de poste (skill `preparer-la-pr`, section 6).
- **Écarté** :
  - un fichier local par poste (dans `.git/`) : chaque membre ne voit que ses
    branches, alors que le problème naît entre deux postes ;
  - un fichier commun sur une branche dédiée du dépôt : un envoi à chaque
    changement, et des conflits entre membres ;
  - un ticket GitHub tenu à la main : vite périmé ;
  - les PR brouillon : absentes d'un dépôt privé en offre gratuite de GitHub
    (vérifier son offre : `gh api orgs/<organisation> --jq .plan.name`, ou
    `gh api user --jq .plan.name` pour un compte personnel). Un vrai
    brouillon compte quand même comme place réservée, pour un passage à une offre
    payante.
- **Évaluation** (grille ci-dessous) : notre code, sans dépendance ; lecture de
  deux champs de plus dans `gh pr list` (`isDraft`, `labels`), vérifiés comme les
  autres (réponse illisible si absents ou d'un autre type) ; les noms d'étiquettes
  ne sont jamais affichés, seuls leurs effets (« [en préparation] », « [pile
  parallèle] »).
- **Conséquences** :
  - une PR `en-preparation` ne se relit ni ne se fusionne ; GitHub ne sait pas
    l'empêcher sur un dépôt privé en offre gratuite (pas de règle de protection) ;
  - les deux étiquettes sont à créer une fois sur GitHub (écriture, avec
    l'accord d'un membre) ;
  - deux réservations à quelques secondes d'écart donnent encore deux hauts : le
    contrôle le détecte ensuite, il ne l'empêche pas ;
  - les PR du bas restent plus longtemps ouvertes pendant qu'on empile dessus :
    une correction en bas de pile déclenche plus souvent des fusions en cascade
    dans les PR du dessus (skill `completer-une-pr-empilee`), avec des conflits
    dans les documents communs ;
  - avec le module « mode boosté » : une chaîne boostée réserve d'un coup toutes
    ses PR à l'activation (skill `travailler-en-mode-booste`, section 3).

### Mode boosté

Module « mode boosté et avancée express », à l'essai. Il exige les modules
« garde-fous de Claude Code » (hook `push_guard.py`) et « PR empilées » (contrôle
de la pile).

- **Contexte** : chaque envoi et chaque ouverture de PR demandent un accord explicite
  dans la conversation (`CLAUDE.md`, « Façon de travailler »). Avec des PR empilées,
  une chaîne de PR attend l'humain à chaque étape : dans le projet d'origine, une PR
  a été publiée à la main, en surveillant l'ouverture de la précédente, préparée
  dans une autre conversation.
- **Décision** :
  - **déclaration** : des branches `boost/`, et un plan écrit dans
    `docs/plans-boost/<nom>.md` (les PR, leur ordre, leur base, ce que chacune
    touche, ses scénarios de vérification, les revues décidées d'avance ; format
    dans le `README.md` du dossier). Demander un tel plan autorise Claude à écrire
    ce seul fichier avant la validation ;
  - **validation** : le message de l'utilisateur `mode boosté : go <nom>`, seul
    dans son message. Un plan lu dans un fichier ne vaut jamais accord à lui seul ;
  - **en mode boosté**, Claude envoie les branches et ouvre les PR du plan sans
    nouvel accord ; tout le reste de `CLAUDE.md` et de `preparer-la-pr` s'applique
    (skill `travailler-en-mode-booste`). Le tour supplémentaire d'une revue n'est
    pas fait, il est signalé dans la PR. Chaque PR porte l'étiquette « mode
    boosté » et le dit en tête de sa description ;
  - **restent interdits** : fusionner, activer la fusion automatique, pousser sur
    `main`, pousser hors des branches du plan, envoyer en forcé la branche d'un
    autre membre, sauter une étape de `preparer-la-pr` ;
  - **la chaîne s'arrête** et prévient l'utilisateur dans les seuls cas de la
    liste des arrêts (skill `travailler-en-mode-booste`, section 5 ; voir « Plus
    d'autonomie en mode boosté », ci-dessous) ; les autres problèmes sont
    tranchés seul, avec une ligne « à valider » ;
  - **intégration par fusion** : une branche envoyée ne se réécrit jamais ; la
    chaîne se met à jour par fusion, et en mode boosté tout envoi forcé est refusé par le hook ;
  - **pause toutes les N PR ouvertes** : Claude s'arrête et demande s'il faut
    continuer ; l'utilisateur renvoie le message de validation. N vaut 5, sauf si
    le plan fixe sa pause (« Pause : toutes les N PR », N de 1 à 10 ; toute autre
    valeur fait refuser le plan). Le hook compte les PR qu'il autorise, une par
    commande (forme simple, ci-dessous), sans les `--dry-run` ; une ouverture qui
    échoue ensuite compte quand même, et sa relance ne compte pas une seconde
    fois ;
  - **réservation de toute la chaîne** : dès « activé », toutes les PR du plan
    s'ouvrent l'une sur l'autre, « [WIP] », avec les étiquettes « mode boosté »
    et `en-preparation`, pour que les autres membres voient la chaîne et se
    posent au-dessus ; les conflits éventuels se règlent en fin de chaîne. Ces
    ouvertures ne comptent pas pour la pause : le hook compte le passage en
    « prête à relire » (`gh pr edit <n> --remove-label en-preparation`, numéro
    écrit), retrouvant la branche dans le suivi des PR du poste. En mode boosté,
    toute autre commande qui nomme l'étiquette (`gh issue edit`, `gh api`,
    commande composée) est refusée, sauf `gh pr list` et `gh pr view` ; la casse
    est ignorée, comme sur GitHub. Limite : un retrait fait dans l'interface de
    GitHub n'est pas compté ;
  - **renommage de la conversation en fin de chaîne**, une seule fois, avec
    toutes les PR : une demande d'autorisation à chaque PR arrêterait la chaîne.
    Chaque membre autorise une fois pour toutes l'outil de renommage de
    l'application, dans ses propres réglages ;
  - **garde-fou automatique** plutôt qu'une phrase : le hook
    `.claude/hooks/push_guard.py` (réglage commun dans `.claude/settings.json`) ;
  - **forme simple** : une commande qui envoie vraiment une branche ou ouvre une PR
    doit être l'envoi seul, sur une ligne simple, dans tous les modes. Contexte :
    la revue de sécurité, puis la relecture de ses corrections, ont trouvé à chaque
    tour de nouvelles façons de cacher un envoi (enveloppes, affectations, `$(…)`,
    commentaires, continuations de ligne…), et chaque correction en ouvrait
    d'autres : chercher les envois dangereux un par un ne finit jamais. Le
    hook n'a plus à comprendre une commande compliquée : il la refuse ;
  - **pratiques à suivre dans le plan**. Contexte : une session ouverte sans
    dossier n'a chargé `CLAUDE.md` qu'après avoir rendu son rapport, hors du format
    de `docs/guide-prompting.md` ; et dans une longue chaîne, le contexte est
    compacté et le détail des skills lus se perd. Avant d'écrire un plan boosté,
    un sous-agent de recherche lit ce qu'un cycle complet demande (projet, étape,
    `docs/guide-git.md`, skills) et rend une fiche courte par PR, écrite dans le
    plan (section « Pratiques à suivre ») et validée avec lui. Tout lire dans la
    conversation principale chargerait les règles et les skills en entier, relus
    à chaque réponse. Un rappel automatique au début de chaque session (hook
    `SessionStart`) a été écarté : `CLAUDE.md` est déjà chargé à ce moment-là, et
    le rappel ne servait qu'aux longues conversations, que la décision suivante
    supprime ;
  - **une session par PR, à l'essai** (skill `travailler-en-mode-booste`,
    section 8). Chaque PR du plan est préparée dans sa propre session, qui
    n'envoie rien. La conversation validée garde seule le contrôle de la pile,
    l'envoi et l'ouverture des PR : le hook et l'état du mode boosté ne changent
    pas. La session de la PR suivante n'est lancée qu'après l'ouverture, l'archive
    et le compte des jetons de la précédente ; faire publier chaque session lancée
    a été écarté (il faudrait étendre le mode boosté à une session que
    l'utilisateur n'a pas validée lui-même, donc changer le hook). Deux sessions en
    même temps seulement si leurs PR n'ont aucun fichier commun ; sinon, ou au
    moindre doute, l'une après l'autre. Pour une session lancée, le plan validé et
    la consigne de la conversation validée valent accord pour préparer en local
    seulement (fichiers du plan pour sa PR, sur sa branche), jamais pour un
    envoi. À réévaluer après la première chaîne (`docs/questions-ouvertes.md`) ;
  - **le plan dans une conversation, la publication dans une autre** :
    - **contexte** : dans le projet d'origine, la conversation validée d'une
      chaîne a porté le plan, ses discussions et la publication de ses PR, soit
      plus de 400 000 jetons de contexte, relus à chaque réponse ;
    - **décision** : la conversation qui écrit le plan s'arrête une fois le plan
      définitif présenté ; `mode boosté : go <nom>` s'envoie dans une nouvelle
      conversation, ouverte dans le dossier où se trouve le plan, qui devient la
      conversation validée et ne fait que publier (sauf le repli où les sessions
      ne peuvent pas être lancées : skill `travailler-en-mode-booste`,
      section 8). Le hook tient l'état du mode boosté par conversation (fichier
      d'état propre à chaque identifiant de session), ce qui le permet ;
    - **conséquences** : la publication repart d'un contexte bien plus petit
      (environ 83 000 jetons dans le projet d'origine ; `docs/guide-prompting.md`,
      « Résumer ou repartir »).
- **Ce que décide le hook**, avant chaque commande Bash ou PowerShell qui contient
  `push`, `merge`, ` pr ` ou l'étiquette `en-preparation` (filtres `if` de `.claude/settings.json`, élargis par
  la revue de sécurité : `env git push`, `/usr/bin/git push` ou
  `gh -R <dépôt> pr merge` échappaient à `git push*` ; le filtre de la fusion
  est `*erge*`, pour voir aussi `Merge`, comme dans la mutation
  `enablePullRequestAutoMerge` d'un `gh api graphql` ; celui de l'étiquette est
  `*reparation*`), et avant chaque commande
  de Monitor ou du terminal de l'application. Une commande visée par plusieurs
  filtres lance le hook plusieurs fois : seul le premier lancement de l'appel
  travaille, les autres s'arrêtent sans écrire ni décider (`claim_call` de
  `hook_support.py`, marqueur par `tool_use_id` ; même règle pour
  `pr_followup_guard.py`). Délai de 30 s par lancement : le hook met d'habitude
  1 à 4 s, mais des pics au-delà de 10 s ont bloqué des commandes dans le projet
  d'origine. La phrase de validation est lue une fois retirés les rappels
  `<system-reminder>` que l'application ajoute en tête du message ; une phrase
  cachée dans un rappel, ou suivie d'un autre texte, n'active rien. L'empreinte
  du plan est calculée sur son texte aux fins de ligne LF (un checkout Windows en
  CRLF ne le fait pas passer pour modifié) :

  | Commande de Claude | Hors mode boosté | En mode boosté |
  |---|---|---|
  | Envoi vers `main` (`HEAD:main`, `--all`, `--mirror` compris, même abrégés : `--mirr`) | refusé | refusé |
  | Envoi de la branche active (sans branche nommée, ou vers `HEAD` ou `@`) quand le hook ne sait pas la lire | refusé | refusé |
  | Envoi vers une autre branche | rien (règle d'accord) | refusé |
  | Envoi vers une branche `boost/` | confirmation demandée à l'utilisateur | accepté si la branche est au plan, sous la forme `git [-C <dossier>] push [-u] origin <branche>` ; tout envoi forcé est refusé en mode boosté |
  | `gh pr create` | rien (confirmation pour une branche `boost/`, ou sans `--head` quand le hook ne sait pas lire la branche active) | accepté si la branche est au plan, avec sa base et l'étiquette ; refusé au-delà de la pause du plan (5 PR par défaut) sans nouvelle validation |
  | `gh pr merge`, fusion automatique | refusé | refusé |
  | Envoi ou ouverture de PR sans la forme simple | refusé | refusé |

  Sans le mode boosté, ce hook sert seul : il refuse à Claude les envois vers
  `main` et les fusions (module « garde-fous de Claude Code »).

- **Forme simple**, exigée de toute commande qui contient vraiment un envoi
  (`git push`) ou une ouverture de PR (`gh pr create`) :
  - une seule commande, sur une ligne, `git` ou `gh` écrit tel quel en tête,
    seules options globales de Git `-C <dossier>` et `--no-pager` ;
  - des mots ordinaires (lettres, chiffres, `_ . / : = + ~ ^ -`) et des textes
    entre guillemets sans `$`, apostrophe inverse ni antislash, ou entre
    apostrophes ; pas de guillemet typographique en PowerShell, qui le lit comme
    un guillemet ;
  - en PowerShell, chaque mot d'un seul morceau : un mot ordinaire, ou un seul
    texte cité, seul dans son mot. Bash colle les morceaux d'un mot
    (`'ori'gin` vaut `origin`), PowerShell non. Sont donc refusés, en
    PowerShell : un texte cité collé à autre chose (`'origin'main`,
    `--title='T'`), un texte vide (`''`, `""`), un `"` entre apostrophes, un
    antislash juste avant l'apostrophe fermante, un point dans un mot qui
    commence par un seul tiret (`-u.x`) ;
  - au plus `2>&1` et un filtre de sortie (`| tail -N`, `| head -N`,
    `| Select-Object -Last N`) ;
  - devant, seules les variables `GIT_TERMINAL_PROMPT`, `GCM_INTERACTIVE`,
    `GH_PROMPT_DISABLED` et `NO_COLOR` (sans effet sur la destination) ;
  - donc ni `&&`, `;`, `cd`, `$(…)`, apostrophe inverse, variable, affectation,
    commentaire, continuation de ligne, enveloppe (`sudo`, `xargs`, `timeout`,
    `env`…) ; la description d'une PR passe par `--body-file <fichier>`.

  « Vraiment » : le hook découpe la commande comme Bash ou PowerShell (lecteur
  écrit pour lui, `push_guard_shell.py`). Un texte cité n'est jamais une
  commande : message entre guillemets, texte saisi cité (`<<'EOF'`), here-string
  PowerShell `@'…'@`, commentaire ; ces textes passent. L'intérieur d'un `$(…)`
  est une commande, même entre guillemets. Le mot `git` suivi de la
  sous-commande `push` compte où qu'il soit dans la commande : `sudo`, `xargs`,
  `find -exec`, `winpty`, `eval`… n'ont pas à être connus d'avance. Prix
  accepté : citer un envoi sans guillemets (`echo git push origin main`) est
  refusé. Faux refus connu, non corrigé : un dossier nommé `git` fait voir deux
  envois, donc `git -C ../git push origin feat/x` est refusé. Une fusion
  (`gh pr merge`, `gh api` dont un mot contient `merge`, sauf `merged`) est
  refusée sous toutes ses formes.

- **Comment il sait qu'on est en mode boosté** : le même script est lancé à chaque
  message (UserPromptSubmit). Si le message entier est la phrase de validation et
  que le plan est lisible, il retient, pour cette conversation seulement
  (identifiant de session), le plan et son empreinte SHA-256, dans
  `~/.cache/projet-push-guard/`. Avant chaque commande, il relit le plan : plan
  absent ou modifié depuis la validation, mode boosté suspendu et tout envoi refusé.
  Plan absent, vide ou illisible à la validation : refus, rien n'est retenu.
  `mode boosté : stop`, une autre conversation ou une nouvelle conversation : mode
  normal. L'étiquette et les deux phrases sont des valeurs du kit, dans
  `push_guard.py`, non réglables.
- **Évaluation** (grille ci-dessous) :
  - auteur : notre code, sur le mécanisme officiel des hooks de Claude Code
    (version 2.1.296 ; champs `if` et `onFailure`, ce dernier depuis la 2.1.295) ;
  - lecture : la commande que Claude va lancer, le plan, la branche active
    (`git symbolic-ref`, `git rev-parse @{push}`) ; le texte de chaque message,
    seulement comparé aux deux phrases, sans rien en garder ;
  - écriture : un fichier d'état par conversation, écrit comme celui de
    `conversation_guard.py` (fichier temporaire au nom imprévisible) ;
  - réseau : aucun ; `UV_PYTHON_DOWNLOADS=never` ;
  - coût : 0,9 à 1,8 s par commande concernée (mesuré dans le projet d'origine,
    dont le démarrage d'uv et de Python). D'où le déclenchement limité aux
    commandes qui contiennent `push`, `merge` ou ` pr `, et non à toute
    commande `git` ;
  - doublons écartés : les règles d'autorisation de Claude Code (`deny`) ne voient
    ni `HEAD:main`, ni `--all`, ni le plan ; le réglage d'autorisations de Claude
    Code qui laisse un classifieur approuver les commandes décide seul, sans plan ;
  - étapes concernées : outil de travail uniquement, rien dans l'application livrée.
- **Conséquences** :
  - **où le hook est lu** : une session dont l'application crée la copie de
    travail prend ses hooks dans son dossier de départ, en général le dossier
    principal ; une session ouverte directement sur le dossier d'une copie prend
    ceux de la copie (« Dossier du projet au démarrage »). Dans le projet
    d'origine, avant que la règle soit établie, une conversation l'a vu muet, une
    autre a fait tourner le hook de sa copie. D'où : garder le dossier principal
    sur `main` à jour après la fusion, et vérifier au début d'une chaîne que la validation
    affiche bien « Mode boosté activé ». Sans ce message, le mode boosté n'est pas
    actif, et `main` n'est peut-être pas protégée des envois de Claude. Le script
    lit la copie de travail par le champ `cwd` de son entrée (plan, branche
    active) ;
  - **session ouverte sans dossier** : ni `CLAUDE.md`, ni les skills, ni les
    hooks du dépôt ne sont chargés tant que la session n'est pas passée dans le
    dépôt. Une fois passée dans le dépôt, la session charge ses hooks, mais
    `${CLAUDE_PROJECT_DIR}` reste le dossier de départ : le script est
    introuvable. Le garde-fou en panne bloque alors les commandes de Claude qui
    contiennent `push`, `merge` ou ` pr `, et aussi, d'après les commandes
    bloquées dans le projet d'origine, celles qui contiennent `$(…)` ou `${…}` ;
    les hooks de message échouent sans bloquer, donc le mode boosté ne peut pas
    s'y activer. Un envoi se fait depuis une session ouverte dans le dépôt.
    Parade, sur chaque poste : une ligne dans son `~/.claude/CLAUDE.md`
    personnel, « Projet <nom du projet> : si la demande concerne ce dépôt et que
    son CLAUDE.md n'est pas chargé, passer d'abord dans le dossier du dépôt et
    lire son CLAUDE.md, avant toute réponse » ;
  - **une session par PR** n'avait jamais été pratiquée au moment de la décision.
    Non vérifié : le lancement de sessions par Claude sur le poste de chaque
    membre, l'autonomie d'une session lancée (elle peut attendre une
    autorisation), et l'archivage de ses conversations. Le rapport d'une session
    lancée n'est pas une preuve : la conversation validée relit la branche avant
    de l'envoyer ;
  - un garde-fou en panne bloque les envois de Claude (`"onFailure": "block"`) :
    uv, Python 3.12 et Claude Code 2.1.295 ou plus sont nécessaires sur chaque
    poste. Pour les messages, il ne bloque jamais (`|| exit 1`, comme
    `conversation_guard.py`) ;
  - en mode boosté, une commande écrite sous une autre forme est refusée et arrête
    la chaîne, sans dégât ;
  - la forme simple ferme, dans tous les modes, chaque test à l'appui
    (`test_push_guard_simple_form.py`) : les 21 façons de cacher un envoi et les
    4 fusions que la relecture des corrections de sécurité avait trouvées encore
    ouvertes (continuation de ligne, commentaire, `$(…)` dans un texte saisi non
    cité, `&&`, variable dans la destination, boucle, affectations PowerShell,
    `xargs`, `winpty`, `eval`, `flock`, `setsid`, `cmd /c`, `find -exec`,
    `sudo -u git gh pr merge`, `gh api` qui fusionne, faux texte saisi…), et
    les formes que le hook refusait déjà une à une (options `-c`, variables
    `GIT_CONFIG*`, enveloppes). Une commande que le hook ne sait pas lire
    (guillemets non fermés) reste refusée ;
  - **branche active illisible** (revue de sécurité, faille 1 ; tests dans
    `test_push_guard_unreadable_branch.py`). Un envoi sans branche nommée, ou vers
    `HEAD` ou `@`, part de la branche active du dossier visé. Quand le hook ne
    savait pas la lire, il concluait « pas `main` » et laissait passer :
    `git -C ~/depot push` (Bash remplace `~`, le hook cherchait un dossier nommé
    `~`), ou `git push` dans le terminal de l'application, qui a son propre
    dossier. Il refuse désormais et demande de nommer la branche
    (`git push origin <branche>`). Dossiers qu'il déclare inconnus : `-C ~…`, sous
    Windows un chemin `/…` autre que `/c/…` (Git Bash le remplace), un dossier
    introuvable ; pour le terminal, tout appel sans `cwd` en chemin complet, ou
    avec `tab_id` (onglet réutilisé). Refusé aussi hors d'un dépôt ou hors d'une
    branche, où Git échouait déjà. `head` est lu comme `HEAD` quelle que soit la
    casse : sous Windows, `git push origin head` envoie la branche active (vérifié
    avec Git 2.56 entre deux dépôts temporaires). Même cause, effet moindre :
    `gh pr create` sans `--head` demande la confirmation quand la branche active
    est illisible ;
  - **mots découpés par PowerShell** (même revue, faille 2 ; tests dans
    `test_push_guard_words.py`). Le hook collait les morceaux d'un mot comme
    Bash. Observé dans Windows PowerShell 5.1 (programme qui affiche ses
    arguments) : `'origin'main` donne deux mots, `'ma"in'` donne `main`, un
    texte vide n'est pas passé au programme (`git push origin ''` envoie la
    branche active), `-o 'a \'` avale les mots suivants, `-u.x` donne `-u` et
    `.x`. D'où la règle des mots d'un seul morceau (forme simple, ci-dessus).
    La lecture large, qui cherche un envoi ou une fusion cachés, finit
    désormais au guillemet fermant un mot qui commence par un texte cité
    (`gh 'pr'merge 12` est une fusion, refusée) et lit un texte vide des deux
    façons, passé et non passé (PowerShell 7.3 le passe). Dans Bash, `""`
    reste un mot : `git -C "" push origin main` n'était plus vu comme un envoi ;
    le texte vide y est lu des deux façons aussi, car `gh` saute lui-même un
    mot vide (`gh pr "" merge` fusionne). La branche active est lue sous son
    nom complet : avec une étiquette nommée `main`, Git écrit son nom court
    `heads/main` (deux régressions de ces corrections, trouvées par la revue
    de sécurité qui les a relues, et corrigées). Non vérifié : PowerShell 7
    (le découpage de `'a'b` en deux mots y est déduit), et ce que le hook reçoit
    vraiment du terminal de l'application ;
  - **écritures voisines** (même revue, gravité faible ; tests dans
    `test_push_guard_variants.py`) : `Merge` avec une majuscule
    (`gh api graphql … enablePullRequestAutoMerge`), une option abrégée que
    Git accepte (`--mirr`, `--al`, `--bran`), et en mode boosté
    `--dry-run=false`, qui ouvrait une vraie PR sans la compter pour la pause
    (une option écrite avec une valeur n'y est plus admise) ;
  - le travail normal passe : `git push -u origin <branche> 2>&1 | tail -3`,
    `GIT_TERMINAL_PROMPT=0 git push …`, `git -C <dossier> push …`,
    `git commit -m "$(cat <<'EOF' … EOF)"`, `gh pr view`, `gh pr list`,
    `gh pr checks`, `git merge --ff-only`. Ce qui n'est pas accepté :
    `cd <dossier> && git push …` (`git -C` à la place), un envoi précédé d'une
    autre commande, plusieurs `gh pr create` dans une commande,
    `gh pr create --body "$(…)"` (`--body-file` à la place), un envoi sans branche
    nommée depuis un dossier que le hook ne sait pas lire (nommer la branche), et
    en PowerShell `--title='T'` (écrire `--title 'T'`), `--body ""` et un titre
    avec des `"` entre apostrophes, que PowerShell 5.1 abîmait déjà ;
  - le hook ne voit que les commandes de Claude : pas celles que l'utilisateur
    lance dans son terminal, dans VS Code (Sync) ou avec `!` dans Claude Code. Sur
    le plan GitHub Free, `main` n'est pas protégée côté GitHub (`docs/securite.md`) ;
  - il protège des erreurs, pas d'un contournement volontaire. Restent ouverts,
    sans test (les chercher ramènerait la recherche sans fin) :
    - un texte exécuté par un autre programme, entre guillemets
      (`eval '…'`, `bash -c "…"`, `cmd /c "…"`, `Invoke-Expression`, un script) ;
      sans guillemets, la forme est refusée ;
    - `git` ou `push` écrit autrement (`g''it`, `pu\sh`, variable, alias Git ou
      PowerShell) : le filtre `if` du réglage ne voit même pas la commande ;
    - un réglage de Git posé hors de la commande : `git config`, `export`,
      `remote.origin.push` ou `push.default=upstream` déjà dans `.git/config`
      (le hook vérifie seulement la destination d'un `git push` sans branche) ;
    - `gh api` qui déplace `main` sans les mots `push`, `merge` ou ` pr `
      (`gh api -X PATCH repos/<dépôt>/git/refs/heads/main …`) ;
    - l'écriture du fichier d'état ;
    - en PowerShell 5.1, un `"` entre apostrophes dans une commande qui cache
      son envoi ou sa fusion : `gh pr 'mer"ge' 12` lance une fusion, et
      `git '-C . "push"' origin main` un envoi, que la lecture large ne voit
      pas. Windows retire ou déplace ces guillemets selon des règles que le
      hook ne recopie pas, et qui changent avec PowerShell 7.3. Un envoi
      accepté, lui, n'en contient jamais ;
    - en PowerShell, un retour chariot seul après un commentaire, ou un
      caractère de contrôle avant `#` ; en Bash, `<<` dans un calcul `$((…))`,
      pris pour un texte saisi ;
    - un fichier `.pyc` modifié dans `.claude/hooks/__pycache__/`, ignoré par
      Git : Python le chargerait à la place du code relu ;
    - constats de la revue de sécurité qui a relu les corrections des deux
      failles, non corrigés, tous antérieurs à ces corrections :
      - gravité moyenne : une option de `git push` suivie d'une valeur que le
        hook ne connaît pas décale les mots. `git push --recurse-submodules
        check origin` depuis `main` passe : le hook prend `check` pour le
        dépôt et `origin` pour la branche, Git envoie la branche active. Même
        effet avec les options abrégées `--push-o`, `--exe`, `--receive`.
        Refusé en mode boosté (option non admise). À corriger en priorité ;
      - `git push origin :/texte:main` (Git coupe au dernier `:`), et depuis
        une copie de travail `git push origin main-worktree/HEAD` ou
        `worktrees/<nom>/HEAD`, que Git envoie vers `main` quand le dossier
        principal y est ;
      - une redirection ou un mot qui disparaît entre `git` et `push`, ou
        entre `gh pr` et `merge` : `git 2>&1 push origin main`,
        `gh pr 2>/dev/null merge 12`, `git $X push origin main` (variable
        vide), en PowerShell `git $null push origin main` ;
      - en Bash aussi, un retour chariot seul juste avant `#` ;
      - en mode boosté, hors de `gh pr create` : `gh api repos/<dépôt>/pulls
        -f …` ouvre une PR hors plan, non comptée, et `gh pr edit <n> --base
        main` change la base sans contrôle ; hors mode boosté,
        `gh pr create -Hboost/x` (valeur collée) évite la confirmation ;
  - faux refus connus, non corrigés (même revue) : une lecture
    `gh api graphql` qui contient `autoMergeRequest` ou `isInMergeQueue` est
    refusée comme une fusion (effet du filtre `Merge`) ; `git push` sans
    branche depuis une branche dont le nom finit par `/main` ; en forme
    simple, `--assignee @me` sans guillemets et `--body-file .\d.md` ;
  - un texte saisi cité (`<<'EOF'`) qui contient une ligne `git push … main`
    passe : c'est un texte. Non cité (`<<EOF`), seuls ses `$(…)` sont des
    commandes ;
  - d'après la documentation des hooks, le hook des messages se déclenche aussi
    pour le message d'une autre session et pour une tâche planifiée : une autre
    session qui enverrait exactement la phrase activerait le mode boosté. Le skill
    interdit à Claude de l'envoyer. Non vérifié en pratique ;
  - l'avertissement « une conversation par sujet » se déclenche à chaque nouvelle
    branche `boost/` : attendu, comme pour une mise à jour en cascade ;
  - quatre fichiers, un par sujet : `push_guard.py` (entrée, trois cas du mode
    nommés, décisions, validation), `push_guard_shell.py` (lecture des commandes
    Bash et PowerShell, forme simple), `push_guard_commands.py` (envoi,
    ouverture et fusion dans une commande, analyse de `git push` et `gh pr`),
    `push_guard_plan.py` (plan et état). Ce que les hooks partagent (dossier,
    lecture et écriture de l'état, recherche de Git, nettoyage des noms recopiés
    pour Claude, identifiant de session, sortie d'un message, UTF-8) est dans
    `hook_support.py` : deux copies avaient divergé. Les hooks sont lancés avec
    `python -I`, qui n'ajoute pas le dossier du script au chemin d'import :
    chaque script l'y ajoute lui-même, en tête ;
  - le lecteur de commandes est borné : 64 niveaux d'imbrication au plus, et une
    seule lecture de chaque caractère (60 `$(…)` imbriqués : bien moins d'une
    seconde ; l'ancien découpage doublait son temps à chaque niveau).

### Plus d'autonomie en mode boosté

- **Contexte** : dans le projet d'origine, chaque problème rencontré arrêtait la
  chaîne et attendait l'utilisateur, alors que la réponse prudente était connue.
- **Décision** : en mode boosté, un problème rencontré est tranché seul, avec
  l'option la plus prudente, un test qui la prouve, son propre commit et une
  ligne « à valider » au journal, en tête du bilan. Seuls arrêtent la chaîne
  (skill `travailler-en-mode-booste`, section 5) : ligne rouge produit,
  dépendance ou téléchargement, données personnelles et secrets, `CLAUDE.md`,
  hooks, réglages et mémoire, action irréversible, refus de fond d'un hook,
  contrôle de la pile qui refuse, panne qui persiste après une relance, pause du
  plan. Un test qui reste rouge après deux essais n'est jamais affaibli : sa PR
  reste `en-preparation` et la chaîne continue. Un conflit de fusion est résolu
  par Claude (commit « à valider »). Un refus de forme du hook est corrigé et
  relancé une fois. La pause se fixe dans le plan (5 PR par défaut).
- **Conséquences** : la chaîne avance sans supervision, et l'humain vérifie en
  fin de chaîne, lignes « à valider » d'abord. Le risque est une décision
  prudente mais fausse, en zone sensible, prise seul : son commit, son test et
  sa ligne « à valider » la rendent visible et réversible, et la relecture
  humaine reste le seul passage vers `main`. Hors mode boosté, rien ne change.

### Suite de l'ouverture d'une PR

Module « garde-fous de Claude Code ».

- **Contexte** : dans le projet d'origine, à l'ouverture d'une PR, Claude a ajouté
  la ligne de `docs/bienvenue.md` mais oublié le renommage de la conversation,
  l'archive et le comptage des jetons, alors que la règle existait (skill
  `preparer-la-pr`, section 6). `CLAUDE.md` demande alors un contrôle automatique
  plutôt qu'une phrase de plus.
- **Décision** : deux hooks autour d'un module commun, `pr_followup.py` (règles,
  état, preuves, messages) :
  - `pr_followup_guard.py` (PostToolUse, après `gh pr create` ou `gh pr edit`,
    et après un renommage ; même lecteur de commandes que `push_guard.py`) :
    après une ouverture réussie, note la PR et rappelle les étapes avec son
    numéro ; après une réservation (`en-preparation`), seulement le renommage ;
    après le passage en « prête à relire »
    (`gh pr edit <n> --remove-label en-preparation`), la suite complète ;
  - `push_guard.py` (PreToolUse), dans tous les modes : refuse le second envoi de
    la branche tant qu'une étape n'est ni faite ni inscrite dans la description ;
  - étapes, dans l'ordre : renommage de la conversation (« PR #N : sujet »),
    archive des conversations, comptage des jetons, ligne de
    `docs/bienvenue.md` ;
  - preuves, jamais la parole de Claude : le renommage de la conversation
    elle-même (`session_id` « self ») avec un titre « PR #N… » ; un commit fait
    sur la branche elle-même (`git log --first-parent --no-merges`), après le
    début de la suite, dans `docs/archives/conversations/` (archive) ou
    `docs/consommation-ia/` (jetons) : une PR du milieu de la pile archive à
    chaque publication, et l'archive de la PR du dessous, apportée par une
    fusion, ne compte pas pour celle du dessus ; une ligne de
    `docs/bienvenue.md` qui cite `#N`, ajoutée depuis le début de la suite ;
  - bienvenue.md et commit envoyé : dans le projet d'origine, un envoi a été
    refusé alors que la ligne existait. Elle avait été écrite dans le commit
    même de l'ouverture, donc avant le début de la suite, et l'envoi partait
    d'un commit détaché (`git push origin <sha>:refs/heads/<branche>`) alors
    que le contrôle lisait la branche locale. Désormais :
    - les preuves sont cherchées dans le commit envoyé ; un commit introuvable
      fait refuser l'envoi ;
    - une ligne qui cite `#N` compte aussi si elle fait partie des changements
      de la PR, comparés à la copie locale de sa branche de base
      (`origin/<base>`, nom lu sur GitHub dans le même appel que la
      description). Une ligne venue de la branche de base (PR du dessous) ne
      compte pas ;
    - une branche de base absente ou inconnue en local laisse le refus, comme
      avant ;
  - étape refusée par son contrôle ou remise à plus tard : une case de la
    description de la PR, lue sur GitHub au moment de l'envoi, qui commence par
    un marqueur fixe : `- [ ] Reporté — <étape> : <raison>` (non cochée, raison
    non vide) ou `- [ ] Sans objet — <étape>` (cochée ou non). Des mots cherchés
    n'importe où dans la case laissaient passer « archive : en attente de
    l'ouverture » ; les cases de réservation (skill `preparer-une-modification`,
    section 7) ne valent pas report, un test le vérifie ;
  - étape faite sur une autre PR : dans le projet d'origine, le skill
    `preparer-la-pr` demandait de cocher la case « Reporté » une fois l'étape
    faite, et le garde-fou refusait une case « Reporté » cochée : pendant une
    mise à jour de la pile, plusieurs PR archivées sur une autre PR (ou sur leur
    branche avant l'ouverture) ne pouvaient plus être envoyées. Désormais, la
    case « Reporté » est remplacée par une case cochée qui nomme la PR :
    « - [x] Archivé — sur la PR #N » ou « - [x] Jetons — comptés sur la PR
    #N » (numéro obligatoire, complément libre après lui, majuscules et
    tirets libres comme pour « Reporté ») :
    - seule cette forme vaut étape faite : une case « Reporté » cochée, même
      avec « fait sur la PR #N » dans sa raison, reste refusée (des mots libres
      dans la raison rouvriraient le défaut des mots cherchés n'importe où) ;
    - le garde-fou ne vérifie pas que la PR #N existe ni qu'elle porte
      l'archive : aucun appel à GitHub de plus, aucune nouvelle cause de refus ;
      comme « Reporté », la case est visible de toute l'équipe et relue ;
    - un test lit chaque case de suite montrée par un skill ou un document
      (hors archives) et vérifie que le garde-fou l'accepte : un exemple qui
      conduirait à un refus fait échouer la CI ;
    - une case placée dans un bloc de code (« ``` » ou « ~~~ ») ou dans un
      commentaire HTML ne compte pas, pour toutes les cases, « Reporté » et
      « Sans objet » comprises (relevé par une revue de sécurité : une
      description qui recopiait les exemples du skill dans un bloc de code
      valait étape faite, sans case visible) ; le numéro de la PR elle-même
      n'est permis par le skill qu'aux branches plus anciennes que le pilote de
      fusion des archives dont l'étape a été faite sur leur branche avant
      l'ouverture : le hook ne le refuse pas, ce qui bloquerait ces PR ;
  - réservation : seul le renommage est exigé avant les envois du travail ; si
    le passage en « prête à relire » n'a pas été vu, l'envoi lit l'étiquette sur
    GitHub et exige alors toute la suite ;
  - avec le module « mode boosté » : renommage non exigé pour une branche
    `boost/` (fait en fin de chaîne) ;
  - état : un fichier sur le poste, hors du dépôt, commun aux conversations et
    copies de travail ; un fichier illisible fait refuser l'envoi ; une PR dont
    la suite est finie en sort une fois l'envoi accepté.
- **Évaluation** : notre code, sans dépendance ; `gh pr view <n> --json
  labels,body,baseRefName` lu seulement quand une étape manque ou qu'une réservation est en
  cours (refus expliqué si GitHub ne répond pas).
- **Limites** :
  - après une repose (rebase) de la branche, un commit d'archive ou de jetons
    d'une PR du dessous peut compter comme preuve (une mise à jour par fusion,
    elle, ne compte pas : `--first-parent --no-merges`) ;
  - une copie locale `origin/<base>` en retard peut compter une ligne de la PR
    du dessous qui cite `#N` : jamais un faux refus, au pire un oubli non vu ;
  - un `gh pr edit` que le lecteur ne sait pas lire n'est pas vu : l'envoi
    suivant le rattrape par l'étiquette lue sur GitHub ;
  - un renommage refusé par l'application est peut-être noté quand même : le
    hook ne lit pas la réponse de l'application (non vérifié) ;
  - en panne, `pr_followup_guard.py` ne bloque rien (la commande a déjà eu lieu)
    et prévient que la suite est à faire sans son aide ;
  - comme `push_guard.py`, il protège des oublis de Claude, pas d'un
    contournement volontaire.

### Contrôles de fin de tour

Module « garde-fous de Claude Code ».

- **Contexte** : dans le projet d'origine, le format de réponse
  (`docs/guide-prompting.md`, « Répondre à Claude Code ») a été oublié deux fois,
  la seconde après une `/security-review` dont la consigne « rapport seul » a été
  suivie à la lettre. `CLAUDE.md` demande alors un contrôle automatique.
- **Décision** : un hook `Stop`, lancé quand Claude s'apprête à rendre la main
  (`.claude/hooks/turn_guard.py`, réglage commun dans `.claude/settings.json`). Il
  fait passer le tour par une liste de contrôles (`CHECKS`) ; si l'un relève un
  manquement, il refuse la fin du tour (`{"decision": "block", "reason": …}`) :
  Claude reçoit la raison et écrit un message de plus, qui corrige. Rien n'est
  effacé ni caché.
  - Extensible : un contrôle est une fonction qui reçoit le tour et rend ses
    manquements ; en ajouter un ne touche pas aux autres. La liste contient le
    contrôle du format et celui du rapport d'une session lancée (ci-dessous).
  - Contrôle du format : un bloc ```text rempli (une ligne « Q… » au moins) dans
    le dernier message ; avant lui, un modèle vide (questions finissant par « : »)
    avec les mêmes étiquettes dans le même ordre ; une ligne vide entre deux
    questions ; sous chacun des deux blocs, hors du bloc, une ligne « Effort
    conseillé pour la session : » suivie d'un niveau de la grille, et jamais ce
    libellé dans un bloc ; aucune proposition du bloc du bas à la première
    personne, hors passages cités.
  - Contrôle du rapport d'une session lancée (module « mode boosté ») : dans le
    projet d'origine, trois sessions lancées sur trois ont rendu la main juste
    après le rapport de `/security-review`, sans envoyer leur rapport à la
    conversation validée (`docs/guide-prompting.md`, « Erreurs de Claude
    constatées »). Règle : quand le message qui ouvre le tour est une consigne
    qui demande un rapport (elle contient « SendMessage » et « Rapport de la
    PR » suivi d'un numéro, « 4 » ou « #105 »), la fin du tour est refusée tant
    qu'aucun appel `SendMessage` dont le message commence par « Rapport de la
    PR » n'est parti dans le tour. Raison donnée : « Envoie ton rapport à la
    conversation validée (SendMessage), ou continue les étapes de ta
    consigne ». Le numéro est exigé : une consigne qui décrit seulement le
    format (« Rapport de la PR N ») ne déclenche rien. Un message que le membre
    écrit lui-même à la session ouvre un autre tour, non contrôlé ; une relance
    de la conversation validée n'en ouvre pas (message d'une autre session) :
    un rapport envoyé plus tôt dans le tour compte toujours. Non vérifié : le
    destinataire du rapport. Rejoué sur les vraies conversations du projet
    d'origine : deux des trois arrêts sont refusés ; le troisième était une
    attente de tests en arrière-plan, que le contrôle laisse passer à juste
    titre ; les fins de tour qui suivent un rapport passent.
  - Pas contrôlé : la ligne en italique, la liste des sous-agents, l'infinitif
    dans une proposition.
- **Évaluation** : notre code, sur le mécanisme officiel des hooks (section
  « Stop » de la documentation). Il lit le dernier message
  (`last_assistant_message`) et, dans le fichier de conversation, les textes de
  Claude depuis le dernier message du membre, et, sur ce tour et le précédent,
  les annonces de travaux en arrière-plan et les notifications de leur fin ; il
  ne les écrit nulle part et sa réponse est un texte fixe. Aucun fichier d'état, aucun envoi réseau. Un hook
  « prompt » (un modèle juge la réponse) a été écarté : des jetons à chaque tour.
- **Conséquences** :
  - un seul refus par tour : quand Claude continue déjà à cause d'un hook Stop
    (`stop_hook_active`), la fin passe toujours, d'où aucune boucle possible ;
  - une donnée incertaine ou une panne ne bloque jamais : le hook se tait. uv et
    Python sortent avec 2 si le script ou Python 3.12 manque, d'où `|| exit 1`
    dans la commande. Délai de 10 s ;
  - seule la conversation principale est contrôlée (`SubagentStop` n'est pas
    branché) ;
  - pendant une attente, aucun contrôle ne tourne : quand un travail lancé en
    arrière-plan (commande, sous-agent, session : textes fixes des résultats
    d'outil) pendant ce tour ou le précédent n'est pas revenu, Claude rend la
    main en attendant et Claude Code le relancera. Un travail est revenu quand
    une notification non vide arrivée après son lancement (message automatique,
    notification livrée pendant que Claude travaille, ou message d'un sous-agent
    ou d'une autre session reçu en fin de tour, méta avec `origin` ; la consigne
    d'un skill, méta sans `origin`, ne compte pas) reprend son identifiant
    (« ID: b1 », « agentId: a1 », « session_id: local_1 », lu juste après
    l'annonce, sur sa ligne ou la suivante) ; une annonce sans identifiant
    lisible est revenue à la première notification non vide qui la suit. Un
    lancement plus ancien ne compte pas. Les mots des notifications sont rangés
    dans un ensemble : le coût ne grandit pas avec le nombre de lancements
    (revue de sécurité). Le travail lancé au tour précédent compte depuis un
    faux refus du projet d'origine (une suite de tests lancée au tour précédent
    tournait encore). Limites : un travail jamais attendu (serveur laissé en
    marche) rend le contrôle muet jusqu'à la fin du tour suivant du membre ; un
    travail lancé deux tours plus tôt et toujours attendu est contrôlé (un refus
    de trop) ; une annonce citée en tête d'un résultat d'outil avec un
    identifiant juste après (page lue, sortie de commande qui l'imite) compte
    comme un lancement, et le contrôle se tait pendant ce tour et le suivant ;
    si Claude Code change les textes d'annonce, le contrôle redevient strict (au
    pire un refus de trop par tour) ;
  - interrupteur personnel : `"env": {"PROJET_STOP_CHECKS": "0"}` dans son
    `.claude/settings.local.json` coupe tous les contrôles (`PROJET` : le
    préfixe du dépôt en majuscules, « Paramètres du dépôt (kit.toml) ») ; un
    contrôle coupé dans `kit.toml` (`format_reponse`, `rapport_session`) est
    sauté lui aussi : l'un ou l'autre suffit ;
  - le format des fichiers de conversation n'est pas garanti par Anthropic :
    s'il change, le contrôle du bloc du haut se tait ;
  - où le hook est lu : dans une session de l'application de bureau ouverte dans
    une copie de travail, le hook vient des réglages du **dossier principal** du
    dépôt, pas de la copie. Il ne contrôle rien tant que la branche du dossier
    principal ne le contient pas : garder le dossier principal sur une branche
    qui le contient, ce que `stack_guard.py` signale déjà ;
  - comme `push_guard.py`, il protège des oublis de Claude, pas d'un
    contournement volontaire.

### Avancée express

Module « mode boosté et avancée express », à l'essai. L'avancée express seule
n'exige aucun hook.

- **Contexte** : dans le projet d'origine, pendant une revue des ressources de
  veille, le membre a dû intervenir à de nombreuses étapes qui pouvaient tourner
  seules (transcription, fiches, classement proposé, évaluation des outils). Le
  mode boosté ne relâche que l'envoi des PR d'un plan, pas les décisions prises
  pendant le travail. Les règles du dépôt sont jugées assez sûres pour avancer sur
  les recommandations de Claude, à condition que chaque décision prise seul soit
  signalée et réversible.
- **Décision** (skill `avancer-en-express`) :
  - **activation** : le membre valide un plan par « Go en avancée express : oui »,
    possible à chaque demande d'accord sur un plan ; d'office en mode boosté. Pas
    de phrase pour le hook : aucun envoi n'est relâché, `push_guard.py` ne
    change pas ;
  - **une grille** de 24 cas sépare ce que Claude fait librement (lire,
    transcrire sur le poste, classer, proposer), ce qu'il décide seul et consigne
    (sous-agent en lecture seule, règle existante qui ne laisse qu'un choix,
    choix de mise en œuvre réversible) et ce qui revient à un humain (métier et
    réglementaire, sécurité, données personnelles, montants, isolation, outils et
    téléchargements, `CLAUDE.md`, hooks et réglages, actions irréversibles,
    envois hors du plan ; fusion toujours interdite). Chaque cas cite sa règle ;
  - **un journal** des décisions prises seul (décision, ligne de la grille, règle
    appliquée, alternative écartée, comment revenir dessus) : tenu dans le
    brouillon de la description de la PR, recopié dans le message de fin, puis
    dans la rubrique « Choix » de la PR. Un dossier `docs/journaux-express/`
    committé a été écarté : la PR et l'archive de la conversation le gardent déjà,
    et `CLAUDE.md` demande déjà que les choix soient documentés dans la PR ;
  - **un seul message de fin** présente le travail, le journal et les questions
    mises de côté ; le membre garde ou annule chaque décision ;
  - **en mode boosté**, un cas « Humain » n'arrête la chaîne que s'il est dans
    la liste des arrêts (« Plus d'autonomie en mode boosté ») ; les autres sont
    tranchés seul, avec une ligne « à valider ». Claude
    peut ajouter seul à un skill un piège constaté pendant la chaîne, avec des
    garde-fous (skill `travailler-en-mode-booste`, section 9 : jamais `CLAUDE.md`,
    un hook, les réglages ni les skills qui définissent l'autonomie, jamais
    retirer une vérification ni élargir ce que Claude fait seul, une seule
    entrée de « Pièges constatés », un commit à part, appliquée par la suite de
    la chaîne seulement après la fusion de sa PR). C'est l'exception à
    « Propose ces leçons sans les appliquer seul » ;
  - **relecture indépendante** de la grille avant la PR (sous-agent) : elle a
    resserré la grille (choix en zone sensible toujours « Humain », toute écriture
    sur GitHub, suppressions locales, mémoire de Claude, revues non prévues,
    « oui » jamais pré-rempli par Claude, règle la plus stricte quand plusieurs
    lignes s'appliquent).
- **Conséquences** : moins d'interventions du membre pendant le recueil et la
  mise en œuvre, une relecture du journal en fin de session à la place. Le
  risque est une décision « Seul » contestable : le journal la rend visible et
  réversible. À juger après les premiers usages (`docs/questions-ouvertes.md`).
- **Journal gardé d'office** :
  - **contexte** : la question « Journal : tout garder », posée dans chaque
    message de fin, demandait une réponse même quand le membre n'avait rien à
    redire ;
  - **décision** : le journal est toujours présenté ; sans réponse, tout est
    gardé (« gardée d'office » dans la colonne « Avis du membre ») ; « annuler
    D3 » reste possible jusqu'à la fusion de la PR, par un commit de correction
    si elle est ouverte ; après la fusion, par une nouvelle PR ;
  - **conséquences** : une question de moins par message de fin. Le risque est
    une décision gardée sans avoir été lue : la relecture de la PR, où le journal
    figure dans la rubrique « Choix », reste le filet.

### Paramètres du dépôt (kit.toml)

À l'essai (`INVENTAIRE.md` du kit, section 8). Tronc commun : lu par les hooks
(`hook_support.py`), les scripts du skill d'archivage (`kit_values.py`) et la CI
(`ci-socle.yml`), quels que soient les modules gardés.

- **Contexte** : les hooks, les scripts et la CI du kit portaient des valeurs à
  adapter dans leur code (nom du projet, dossiers du code, règles Semgrep). Un
  dépôt qui les réglait retouchait des copies du kit, et chaque mise à jour du kit
  écrasait ses réglages ou faisait un conflit. Les skills ont le même besoin,
  réglé par leurs `DEPOT.md` (`CLAUDE.md`, « Consignes du dépôt »).
- **Décision** : un fichier par dépôt, `.claude/kit.toml`, écrit à l'import
  (procédures du modèle `accueil/` du kit). Il dit ce qui vient du kit et à quel
  commit, les valeurs du dépôt et les contrôles coupés, chacun avec son risque.
  **Sans lui, les valeurs du kit s'appliquent** : un dépôt installé à l'ancienne
  se comporte comme avant. Seule exception, décidée après la revue de sécurité
  du chantier : l'export des conversations refuse quand la liste des mots à
  masquer du dépôt manque et qu'une autre liste `*-mots-a-masquer.txt` est dans
  `~/.claude` (avec ou sans ce fichier). Exemple complet : `.claude/kit.exemple.toml`, que rien
  ne lit, sauf un test qui vérifie qu'il est valide une fois le commit et
  la date de l'import remplacés ; tel quel, `--check` le refuse (commit nul,
  date modèle), pour qu'une copie oubliée ne passe pas.

| Rubrique | Clé | Type | Sans fichier | Règle |
|---|---|---|---|---|
| `[kit]` | `schema` | entier | — | obligatoire, vaut 1 (`1.0` refusé) |
| | `commit` | texte | — | obligatoire, 40 caractères hexadécimaux, jamais le commit nul |
| | `date_import` | texte entre guillemets | — | obligatoire, une date réelle au format JJ/MM/AAAA |
| | `nom`, `reference` | texte | — | information |
| `[projet]` | `nom` | texte | — | obligatoire |
| | `prefixe` | texte | `projet` | `[a-z][a-z0-9-]{0,30}` |
| | `dossiers_code` | liste de textes | `["backend"]` | chemins relatifs, sans `..`, sans espace au bord ni caractère de contrôle ; casse ignorée à la comparaison |
| | `type`, `python`, `dossiers_tests` | texte, liste | — | information |
| `[seuils]` | `contexte_jetons` | entier de 1 à 1 000 000 | 200000 | la variable personnelle garde la priorité ; au-delà de la plus grande fenêtre de contexte, l'avertissement ne viendrait jamais |
| | `comptage_jours` | entier de 1 à 31 | 7 | au-delà d'un mois, le rappel n'en est plus un |
| `[ci]` | `regles_semgrep` | liste de textes | `p/python`, `p/django`, `p/github-actions` | chaque règle : `p/[a-z0-9-]+` |
| `[modules]`, `[outils]`, `[documents]`, `[squelettes]` | libres | listes de textes | — | information ; seuls les types sont vérifiés |
| `[controles]` | `<nom>` | booléen | `true` | un nom de la liste ci-dessous |
| | `risque_<nom>` | texte | — | obligatoire et non vide si `<nom> = false` |

- **Le préfixe** donne les noms qui portaient un repère « nom du projet » :
  dossiers d'état des hooks (`<prefixe>-conversation-guard`, `-push-guard`,
  `-pr-followup`, `-skill-reminder`, `-bienvenue`, `-comptage-jetons`), variables
  `<PREFIXE>_CONTEXT_THRESHOLD` et `<PREFIXE>_STOP_CHECKS`, pilote
  `<prefixe>-archives`, listes personnelles
  `<prefixe>-dossiers-de-conversations.txt` et `<prefixe>-mots-a-masquer.txt`.
- **Les dossiers du code** (`dossiers_code`) : ceux que surveille
  `skill_reminder.py` et qu'attend `measure_reads.py`.

| Contrôle | Ce qu'il fait | Coupé, il… |
|---|---|---|
| `verification_version` | contrôle de la pile au démarrage (`stack_guard.py`) | se tait |
| `nouveautes_bienvenue` | résumé de `bienvenue.md` au démarrage | n'est pas donné |
| `dossier_du_projet` | `project_guard.py` | se tait |
| `une_conversation_par_sujet` | avertissements de branche et de palier | se tait |
| `rappel_comptage` | rappel du comptage des jetons | se tait |
| `rappel_skill` | `skill_reminder.py` | se tait |
| `suite_pr` | rappel après l'ouverture d'une PR, refus du second envoi | ne rappelle ni ne refuse |
| `mode_booste` | phrases d'activation du mode boosté | reste sans effet ; une chaîne déjà validée est suspendue (envois et PR refusés) jusqu'à « mode boosté : stop », lu même mode coupé |
| `format_reponse`, `rapport_session` | contrôles de fin de tour (`turn_guard.py`) | est sauté |
| `pre_commit`, `ci`, `test_descriptions_des_skills`, `test_depot_md` | déclarés seulement | est affiché au démarrage ; aucun outil ne le lit |

- **Ne se coupent pas** : le garde des envois (refus d'un envoi vers `main`, d'une
  fusion, d'une commande illisible) et l'affichage du démarrage lui-même. Un garde
  de sécurité ne se coupe pas par un fichier du dépôt.
- **Lecture** : `hook_support.py` lit le fichier avec `tomllib`, depuis
  l'emplacement du hook, selon les règles de `kit_rules.py` ; `tomllib` ne se
  charge que si le fichier existe. Une
  clé ou une rubrique inconnue est une erreur, hors des quatre rubriques
  d'information : une faute de frappe ne coupe ni ne règle rien en silence.
  **Une erreur invalide tout le fichier** : un contrôle coupé sans ligne de risque
  reste donc actif.

| Cas | Hooks | Scripts du skill d'archivage | `kit_status.py --check` |
|---|---|---|---|
| fichier absent | valeurs du kit, silence | valeurs du kit | « absent : valeurs du kit », code 0 |
| illisible, syntaxe fausse, vide, plus de 64 Ko, trop imbriqué, enregistré avec une marque d'ordre (BOM), clé inconnue, contrôle coupé sans risque, préfixe refusé | valeurs du kit, aucun contrôle coupé | refus avant toute écriture, « Rien n'a été écrit », code 1 | une ligne par erreur, code 1 |

- **Au démarrage**, `kit_status.py` (entrée du groupe `SessionStart` de
  `.claude/settings.json`, toujours code 0) dit une ligne par contrôle coupé, au
  membre et à Claude, avec son risque (texte du dépôt, présenté comme tel et non
  comme une consigne : une ligne, caractères imprimables, 300 caractères au
  plus) ; un fichier invalide, avec ses erreurs (dix au plus, puis leur nombre ;
  texte du dépôt, présenté comme tel) et « les valeurs du kit s'appliquent,
  aucun contrôle n'est coupé » ; sinon, rien.
- **En ligne de commande** : `python .claude/hooks/kit_status.py --check` (contrôle
  du fichier) et `--valeur <clé>` (`projet.prefixe`, `projet.dossiers_code`,
  `seuils.contexte_jetons`, `seuils.comptage_jours`, `ci.regles_semgrep`).
- **CI** : `ci-socle.yml` lance `--check`, puis lit ses règles Semgrep par
  `--valeur ci.regles_semgrep`. Le job Semgrep exige donc
  `.claude/hooks/kit_status.py`, `hook_support.py` et `kit_rules.py`, trois
  fichiers du tronc commun (`README.md`, « Lancer les tests des outils de Claude
  Code ») : un dépôt
  qui retire le module « garde-fous de Claude Code » les garde.
  `ci-backend.yml` et `ci-frontend.yml` ne lisent pas `kit.toml`.
- **Scripts du skill d'archivage** : un second lecteur, `kit_values.py`, dans le
  dossier du skill, qui ne lit que `schema`, `prefixe` et `dossiers_code`. Les
  règles sont les mêmes : `kit_rules.py` existe en deux copies identiques, dans
  `.claude/hooks/` et dans le dossier du skill, et un test vérifie qu'elles le
  restent, octet pour octet (modifier l'une, c'est recopier l'autre). Les
  scripts n'importent pas `hook_support.py` : un skill ne dépend pas du dossier
  des hooks.
- **Tests** : la variable `KIT_TOML` désigne un autre fichier. Les `conftest.py`
  des hooks et du skill d'archivage la règlent sur un chemin absent : les tests
  éprouvent toujours les valeurs du kit, même dans un dépôt qui a son `kit.toml`.
  Le test de forme des `DEPOT.md` (`tests/test_depot_md.py`) lit, lui,
  `.claude/kit.toml` à son emplacement : avec ce fichier, il exige aussi chaque
  valeur que les skills attendent du dépôt.
- **Modification** : `.claude/settings.json` porte une règle `ask` sur
  `Edit(./.claude/kit.toml)`, qui demande l'accord du membre avant que Claude
  modifie le fichier par ses outils d'édition. `CLAUDE.md` (« Consignes du
  dépôt ») le réserve à l'import ou à un accord explicite.
- **Conséquences et limites** :
  - **couper `verification_version` fait aussi taire le résumé de
    `bienvenue.md` et l'avertissement du pilote de fusion des archives** : tous
    deux dépendent de la même vérification de la pile (`stack_guard.py`).
    Couplage gardé pour cet essai ;
  - **le rappel du comptage dit toujours « une fois par semaine »**, même quand
    `comptage_jours` vaut une autre valeur : seul le délai suit le réglage.
    Limite acceptée pour cet essai ;
  - **la règle `ask` ne couvre pas une commande shell** qui écrirait le fichier
    (redirection, script) : seule la consigne de `CLAUDE.md` l'interdit. Risque
    accepté ; un changement de `kit.toml` se voit aussi dans la PR ;
  - **changer `prefixe` dans un dépôt en service** fait perdre l'état des hooks
    (mode boosté en cours, suite des PR) et ne retrouve plus les listes
    personnelles (mots à masquer, dossiers de conversations) : il ne se règle
    qu'à l'import. Pour les mots à masquer, l'export refuse alors si une autre
    liste est dans `~/.claude` ; un fichier vide au nouveau nom dit « rien à
    masquer » ;
  - **`.gitattributes` ne lit pas `kit.toml`** : le nom du pilote
    `<prefixe>-archives` s'y écrit à la main, et son repère reste ;
  - **un hook de plus au démarrage** : de 0,56 à 0,95 s mesuré sur un poste
    chargé ; non vérifié si Claude Code lance en parallèle les hooks d'un même
    groupe ;
  - jamais éprouvé dans un projet : `kit.toml` lu par les hooks, au-delà d'un
    essai de `--check` sur le fichier d'un dépôt d'essai.

### Limites connues de la CI

À consulter quand la CI échoue ou se comporte de façon inattendue.

| Limite | Conséquence | Que faire |
|---|---|---|
| Semgrep télécharge ses règles à chaque passage : seule la version du programme est figée | Une PR peut passer au rouge sans changement de code | Lire dans le journal du job le nom de la règle. Faille réelle : corriger. Fausse alerte : `# nosemgrep: <règle>` avec un commentaire qui justifie, signalé dans la PR. |
| ruff et Semgrep sont indépendants : seul `# noqa` est contrôlé (PGH004, RUF100) | Une alerte Semgrep peut être tue sans nom de règle ni justification | Le relecteur cherche `nosemgrep` dans le diff de chaque PR. |
| En CI, gitleaks scanne l'historique de toutes les branches | Un secret présent sur n'importe quelle branche fait passer toutes les PR au rouge ; une fausse alerte aussi | Vrai secret : le changer immédiatement et prévenir l'équipe. Fausse alerte : ajouter son empreinte dans `.gitleaksignore`, avec la raison dans la PR. |
| Le plan gratuit de GitHub ne bloque pas la fusion d'une PR rouge sur un dépôt privé | Rien n'empêche techniquement de fusionner malgré une alerte | Règle d'équipe : PR rouge, pas de fusion. |
| Un hook qui corrige tout seul (ruff, fin de fichier, espaces) fait échouer le job | CI rouge pour un correctif trivial | Sur son poste : `pre-commit run --all-files`, committer, pousser ; puis `pre-commit install` si ce n'était pas fait. |
| `pre-commit run --all-files` ne voit que les fichiers déjà suivis par Git | Un fichier neuf échappe aux hooks lancés à la main | `pre-commit run --files <fichiers>` pour les nouveaux fichiers. |
| Semgrep lancé en local dans Docker sous Windows peut ne jamais finir : il parcourt tout le dossier partagé, environnements `.venv` compris | Commande sans fin, conteneur qui continue de tourner | Masquer chaque `.venv` au conteneur (`-v /src/<dossier>/.venv`) ; toujours `--rm` et `--name` ; vérifier à la fin qu'aucun conteneur ne reste. |
| pre-commit et Semgrep sont installés par `pip` en version figée, sans vérification d'empreinte | Un paquet falsifié publié sous ce numéro de version serait installé | Risque faible : PyPI interdit de republier un numéro de version. À durcir avec un fichier de verrouillage quand le projet en a un. |
| Versions figées, sans mise à jour automatique | Les corrections de failles des nouvelles versions ne nous profitent pas | Mise à jour manuelle dans une PR `chore`, version publiée depuis au moins deux semaines ; pour une action GitHub, empreinte vérifiée avec `git ls-remote`. |
| Pannes passagères du réseau pendant l'installation des outils : registre npm (`npm audit signatures` : `FETCH_ERROR … invalid json response body`) ou serveur des modules Go (gitleaks construit par `go install` : `proxy.golang.org … stream error`) | Un travail passe au rouge sans rapport avec la PR ; les autres PR, à la même configuration, restent au vert | Relancer le seul travail en échec (`gh run rerun <passage> --failed`), sans autre changement ; tout autre échec se diagnostique (skill `corriger-un-bug`). |

### Une base de test par dossier

Module backend. Chaque dossier du dépôt (dossier principal, copies de
`.claude/worktrees/`) a sa propre base de test,
`test_<APP_DB_NAME>_<8 caractères tirés du chemin du dossier>`
(`backend/tests/database_names.py`, appliqué par `backend/tests/conftest.py`).
Dans le projet d'origine, deux suites lancées en même temps dans deux copies se
disputaient la même base : la seconde la supprimait pour la recréer et échouait
(« is being accessed by other users »). Deux suites lancées en même temps dans deux
dossiers ne se gênent plus ; dans le même dossier, si : lancer une seule suite à
la fois par dossier. Une suite interrompue (fenêtre fermée, poste éteint) laisse
sa base sur le serveur local : la suite suivante du même dossier la remplace, et
celle d'une copie supprimée se retire à la main (`DROP DATABASE`).

### Durée des tests

À consulter quand les tests deviennent trop lents. Rien ne se décide avant d'avoir
mesuré : une cause déduite de la lecture du code n'est pas une cause mesurée.

Causes fréquentes (constatées dans le projet d'origine, à vérifier dans le sien) :

| Cause | Pourquoi elle coûte |
|---|---|
| Une vraie connexion par l'API dans beaucoup de tests | La vérification d'un mot de passe est un calcul volontairement lent. |
| Un jeu de données fictif complet créé pour chaque test | Des dizaines d'écritures, deux fois pour un test d'isolation. |
| Couverture toujours mesurée | De l'ordre de 20 à 30 % de temps en plus. |
| Un seul processus ; base dans Docker sous Windows | Tests l'un après l'autre ; chaque requête traverse la machine virtuelle de Docker. |

Pistes, de la plus simple à la plus lourde :

1. **Mesurer d'abord** : `pytest --durations=25 --no-cov` liste les 25 tests les
   plus lents et dit quelle cause pèse vraiment.
2. **Au quotidien** : ne lancer que les tests concernés, sans couverture ; la suite
   complète avant la PR, et la CI la relance. Aucun changement de code.
3. **Connexion sans mot de passe** dans les tests qui ne portent pas sur la
   connexion (`force_login` de Django), après avoir vérifié que la connexion du
   projet ne fait rien de plus que celle de Django.
4. **Tests en parallèle** : gain important, mais nouvelle dépendance à évaluer avec
   la grille ci-dessous.

<à adapter : la durée mesurée, la date de la mesure et la décision prise.>

## Cycle de travail

Le cycle complet, les commandes et la résolution des problèmes sont décrits dans
`docs/guide-git.md`. La façon de rédiger une demande à Claude Code est décrite dans
`docs/guide-prompting.md`.

## Évaluer un outil avant de l'adopter

Un plugin, un MCP ou un skill s'exécute avec accès au dépôt : il s'évalue comme une
nouvelle dépendance. Avant toute proposition, Claude Code applique cette grille et
présente le résultat ; rien n'est installé sans accord explicite.

1. **Qui le publie ?** Dépôt officiel de l'éditeur annoncé ? Auteur identifiable ?
2. **Licence** compatible avec un usage commercial ?
3. **Ce qu'il fait concrètement** : quels fichiers lit-il, lesquels modifie-t-il ?
4. **Exécution et réseau** : lance-t-il des commandes ou un script d'installation ?
   Envoie-t-il des données à un service tiers (télémétrie comprise, souvent
   activée par défaut) ? Lesquelles ?
5. **Maintenance** : activité récente, problèmes signalés, et trois chiffres à
   relever : le nombre de mainteneurs (un seul est un risque), le nombre de
   versions publiées dans l'année (très élevé : mises à jour sans fin ; nul :
   projet à l'arrêt), le nombre de dépendances qu'il entraîne. Une popularité
   affichée (étoiles GitHub) ne prouve rien.
6. **Doublon** : fait-il mieux qu'un outil déjà présent ?
7. **Coût.**
8. **Étapes concernées**, jusqu'au déploiement.
9. **Décision** : adopter, tester sur une branche dédiée, ou rejeter ; l'inscrire
   dans le tableau ci-dessous.

Règles d'installation :

- Jamais un ensemble d'outils en bloc : on ne reprend que l'élément utile.
- Version figée, sans mise à jour automatique. Le tableau note la version et sa
  date de publication.
- Pour quelques éléments seulement (des icônes, un composant), les recopier dans le
  dépôt avec leur licence, leur auteur et leur version plutôt qu'installer le
  paquet entier.
- Skills : format Agent Skills (dossier `.claude/skills/`). Un skill extérieur est
  lu, puis recopié à la main, seulement si sa licence le permet (MIT, Apache-2.0…),
  avec son fichier de licence, son auteur, sa source et sa version. Sans licence ou
  avec une licence restrictive, on écrit le nôtre avec nos mots.

## Décider d'un outil maison

Un outil écrit par l'équipe (script d'un skill, hook, contrôle de la CI) se décide
comme une dépendance, dans une section datée de ce document, sous cette forme :

- **Contexte** : le problème constaté, avec un exemple daté.
- **Décision** : ce que fait l'outil, quand il se lance, ce qu'il lit et écrit.
- **Évaluation** : la grille ci-dessus, point par point.
- **Conséquences** : ce qui change pour l'équipe, ce que l'outil ne couvre pas.
- **Écarté, pourquoi** : les autres solutions envisagées, une ligne chacune.
- **Non vérifié à la date de la décision** : ce qui reste supposé, à lever plus tard.

## Outils retenus et écartés

Point de départ repris du projet d'origine : à réévaluer avec la grille au moment de
les adopter (licences et versions à confirmer).

| Outil | Source, licence | Statut | Quand | Raison |
|---|---|---|---|---|
| Règles S de ruff, Semgrep, pip-audit, npm audit, alertes Dependabot | Officiels, open source | Retenus | Dès la CI (npm audit : avec l'interface) | Failles dans le code et les dépendances |
| pytest-cov | PyPI, MIT | Retenu | Avec le backend | Mesure de la couverture des tests |
| psycopg 3 | LGPL-3.0, usage commercial permis sans modification | Retenu | Avec le backend | Pilote PostgreSQL recommandé par Django |
| pytest-django | pytest-dev, BSD-3-Clause | Retenu | Avec le backend | Tester Django avec pytest |
| django-stubs | typeddjango, MIT | Retenu | Avec le backend | Pour que mypy comprenne Django |
| Faker | joke2k, MIT | Retenu | Avec le backend ; tests des scripts du module « conversations et jetons » (`ci-skills.yml`, sans le backend) | Données de test fictives, générées sur place, sans appel réseau ; outil de test uniquement |
| `/code-review`, `/security-review`, `/simplify` | Intégrés à Claude Code | Retenus | Dès le départ | À utiliser avant tout outil extérieur qui ferait la même chose ; moments d'utilisation dans `preparer-la-pr` et `relire-une-pr`. `/simplify` modifie le code : lancé seulement après accord. |
| Format Agent Skills | Anthropic, Apache-2.0 | Adopté | Dès le départ | Procédures de travail dans `.claude/skills/` |
| CLI `npx skills` | Vercel Labs, MIT | Écarté | — | Télémétrie activée par défaut ; inutile (copie manuelle) |
| Agent du projet `lecteur` (`.claude/agents/lecteur.md`) | Mécanisme officiel d'Anthropic (sous-agents de Claude Code) ; définition écrite par nous | Adopté | Dès le départ | Fixe Haiku et l'effort bas pour les lectures simples, que l'agent `Explore` ferait sur le modèle de la session ; lecture seule, sans verdict (`docs/guide-prompting.md`, « Sous-agents ») |
| Relecture multi-agents en boucle (skill « QA-swarm ») | Paul D'Ambra (PostHog) | Écarté pour l'instant | À revoir si une relecture humaine trouve un défaut que nos revues ont laissé passer | 4 relecteurs en parallèle, jusqu'à 3 tours : jusqu'à 12 relectures par PR, une dizaine de fois le coût d'une relecture. La boucle automatique contredit la règle d'arrêt des revues (skill `preparer-la-pr`, « 2. Revues ») ; déjà couvert par `/code-review`, la relecture structurelle et `/security-review` |
| `claude-code-setup` (plugin) | Anthropic (`anthropics/claude-plugins-official`), Apache-2.0 | Écarté | — | Recommande des automatisations sans rien modifier ; doublon de nos skills et de la grille ; ses recommandations par défaut contredisent nos choix. Des copies tierces portent le même nom |
| Find Skills | — | Écarté | — | Cherche et installe des skills parmi des milliers, non vérifiés : même logique que `npx skills` ; nos skills sont recopiés à la main après évaluation |
| Skills d'Emil Kowalski (`emilkowalski/skills`) | Emil Kowalski, MIT | Non installés ; idées reprises | — | Aucune version publiée, changements chaque semaine. Idées de `review-animations` et `break-ui` réécrites dans `concevoir-un-ecran`. Des copies non officielles portent son nom |
| security-audit-skill | Cloudflare, MIT | À tester | Avant la pré-commercialisation | Audit complet du dépôt avant le test d'intrusion |
| StackHawk, ZAP, Strix | StackHawk (payant) ; ZAP (Apache-2.0) ; Strix (`usestrix/strix`, Apache-2.0) | À comparer ; Strix candidat sous conditions | Avant le pilote | Test de sécurité automatique de l'application en fonctionnement. Strix : agents d'IA qui attaquent l'application depuis un conteneur Docker, un seul mainteneur PyPI ; envoie le code et les réponses de l'application au fournisseur d'IA choisi ; télémétrie active par défaut (coupée par `STRIX_TELEMETRY=0`). Conditions : version figée, télémétrie coupée, environnement de test isolé, données fictives, modèle d'IA validé par l'équipe, code de télémétrie lu avant tout essai. Idée reprise : ne signaler une faille qu'avec sa preuve d'exploitation |
| Locust | locustio, MIT | Candidat | MVP stress-testé | Tests de charge |
| shadcn/ui | shadcn (Vercel), MIT | Écarté comme outil dans le projet d'origine ; modèle de lecture | Démarrage de l'interface | Copie dans le dépôt des composants dont les styles n'existent pas dans un système de design à soi, à réécrire ; sa ligne de commande entraîne des dizaines de dépendances, dont un serveur MCP. Ses compositions (code MIT) servent de modèle pour habiller la base de composants |
| Base UI (`@base-ui/react`) | MUI, MIT | Retenu dans le projet d'origine, installé avec sa première fenêtre | Avec le premier composant interactif complexe | Composants accessibles sans style (fenêtre, menu, liste déroulante : focus piégé, page inerte, Échap), habillés avec les jetons ; peu de dépendances. Fenêtre commune : `docs/architecture.md`, « Fenêtres, formulaires et actions ». Version, mainteneurs et avis de sécurité à revérifier à l'installation |
| Radix (`radix-ui`) ; React Aria Components | WorkOS, MIT ; Adobe, Apache-2.0 | Écartés dans le projet d'origine | Démarrage de l'interface | Radix : des dizaines de sous-paquets, shadcn/ui l'a quitté pour Base UI. React Aria : accessibilité de premier ordre, API plus lourde ; à revoir si Base UI manque d'un composant |
| npm, avec `frontend/.npmrc` | Fourni avec Node | Retenu | Avec l'interface | Un outil de moins que pnpm, yarn ou bun ; versions exactes, 14 jours minimum, aucun script d'installation |
| Vite, React, TypeScript, Tailwind CSS | Officiels, open source | Retenus | Avec l'interface | Socle de l'interface (`CLAUDE.md`, « Stack ») |
| eslint et typescript-eslint, Prettier | Officiels, open source | Retenus | Avec l'interface | Règles strictes et mise en forme |
| Vitest | vitest-dev, MIT | Retenu | Avec l'interface | Tests des fonctions, sans navigateur |
| Playwright | Microsoft, Apache-2.0 | Retenu | Avec l'interface | Écrans dans un vrai navigateur, aux trois tailles, captures |
| axe-core et `@axe-core/playwright` | Deque, MPL-2.0 | Retenus | Avec l'interface | Contrôle d'accessibilité WCAG A et AA |
| Hey API (`@hey-api/openapi-ts`) et zod | Open source | Retenus | Avec le pont backend et interface | Types et schémas de vérification tirés du schéma de l'API |
| faster-whisper (transcription, revue des ressources) | SYSTRAN, PyPI, MIT ; modèles Systran MIT (Whisper d'origine Apache-2.0) | Retenu, poste seulement | Module « veille » | Transcription locale ; lancé avec `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`, `HF_HUB_DISABLE_IMPLICIT_TOKEN=1` et un modèle déjà en cache : aucun appel réseau (sans ces variables, il interroge Hugging Face même avec le modèle en cache) |
| PyAV (paquet `av`, lecture vidéo) | PyAV-Org, PyPI, BSD-3 ; FFmpeg embarqué, probablement GPL (non vérifié dans le projet d'origine) | Retenu, poste seulement | Module « veille » | Dépendance de faster-whisper et extraction d'images ; jamais distribué avec le produit, à cause de la licence de FFmpeg |
| Pillow (images, planches-contact) | python-pillow, PyPI, MIT-CMU | Retenu, version 13.0.0 ou plus | Module « veille » | Planches-contact ; nombreux avis de sécurité (critique jusqu'à 12.3.0, `docs/securite.md`) : toujours la dernière version, car il traite des fichiers venus d'Internet |
| `claude-video` (skill `/watch`) | Bradley Bonanno (`bradautomates/claude-video`), MIT | Écarté ; idées reprises | Module « veille » | Télécharge la vidéo par son adresse (yt-dlp), en tire les images avec ffmpeg, la transcrit par les sous-titres du site, par WhisperX (environ 1,5 Go à télécharger) ou par un service en ligne ; le moteur Gemini envoie toute la vidéo à Google, et il est choisi d'office dès qu'une clé est présente. Contraire à « rien ne sort du poste », et faster-whisper, PyAV et Pillow font le même travail. Idées reprises dans `revue-des-ressources` (images aux changements de plan, horodatage, nombre d'images selon la durée, consignes de lecture) ; retrait des doublons écarté (il perd les diapositives qui ne diffèrent que par le texte) |
| <à adapter : outils propres au projet> | | | | |
