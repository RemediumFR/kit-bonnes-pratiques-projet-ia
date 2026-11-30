# Kit de bonnes pratiques — mode d'emploi

Ce kit permet de démarrer un nouveau projet de logiciel avec la méthode de travail
mise au point sur un projet précédent, où le code était écrit en grande partie par
Claude Code. Il se compose d'un tronc commun, utile à tout projet, et de modules à
prendre à la carte.

Dernière mise à jour : 29/11/2026.

| Contenu | À quoi il sert |
|---|---|
| `BONNES-PRATIQUES.md` | Le catalogue : toutes les pratiques, une ou deux lignes chacune, par thème. À lire en premier. |
| `modeles/` | Les fichiers prêts à copier à la racine du nouveau dépôt : règles pour Claude, procédures (skills), configuration, CI, documents. |
| `accueil/` | Le modèle du dépôt d'accueil d'un poste, à l'essai : un dépôt personnel d'où l'on s'oriente entre ses dépôts, qui dit quels outils s'appliquent à chacun et garde la documentation du poste (section « Mettre en place un dépôt d'accueil »). |
| `INVENTAIRE.md` | D'où vient chaque partie du kit, ce qui reste à écrire, ce qui n'est pas repris et pourquoi. |
| `README.md` | Ce mode d'emploi. |
| `CLAUDE.md` | Règles de Claude Code pour travailler dans le kit lui-même (pas à copier) : façon de répondre, sources et noms propres, inventaire, repères. |
| `.claude/settings.json` | Garde-fous des sessions ouvertes dans le kit lui-même (pas à copier), à l'essai : contrôle du format de réponse en fin de tour, avec le hook des modèles, et règles qui freinent les fusions et les envois vers `main`, sans garantie. `.gitignore` écarte les réglages personnels (`.claude/settings.local.json`). |
| `LICENSE` | La licence MIT du kit (section « Licence et auteur »). |

**Statut.** Le kit a été mis à jour en trois lots à partir de l'état du projet
d'origine au 17/11/2026 : tronc commun et catalogue (lot 1), backend et interface
(lot 2), modules à la carte et garde-fous de Claude Code (lot 3). Les trois sont
faits (tableau ci-dessous). Une mise à jour 4 a repris ce que le projet d'origine
avait appris jusqu'au 21/11/2026 (`INVENTAIRE.md`, section 11) : lots 4A (tronc
commun et PR empilées) et 4B (garde-fous, mode boosté, conversations et jetons) ;
son lot 4C, jamais écrit, est absorbé par la mise à jour 5. Celle-ci reprend ce
que le projet d'origine a appris jusqu'au 25/11/2026, en cinq lots (section 12) :
les lots 5A (tronc commun), 5B (PR empilées, conversations et jetons), 5C
(garde-fous et mode boosté), 5D (backend, pont, données personnelles) et 5E
(interface et veille) sont faits. La plupart de ces pratiques
n'avaient pas encore été relues par un autre membre de l'équipe du projet d'origine :
une base solide, pas encore éprouvée. Quatre modules nés hors du projet d'origine
sont entrés à l'essai, par décision humaine (`INVENTAIRE.md`, section 8) : « pause
avant la limite d'usage » le 26/11/2026, « choix du modèle et de l'effort »,
« nettoyage de projet » et « orchestration de sous-sessions » le 29/11/2026.
Depuis le 29/11/2026, le kit rassemble aussi les améliorations nées dans tous les
dépôts qui l'utilisent, ou écrites directement dans le kit (`CLAUDE.md` du kit) :
le modèle du dépôt d'accueil (`accueil/`) et, dans la revue de veille, les images
aux changements de plan sont entrés ainsi, à l'essai.

**Hypothèses.** Le kit suppose : GitHub et son outil en ligne de commande (`gh`) ;
un relecteur et un responsable métier ; l'application de bureau Claude ou Claude
Code dans un terminal ; des postes Windows avec Git Bash ; une équipe francophone ;
une feuille de route par étapes. La page d'accueil retire une ligne dès que
l'auteur de la PR suivante l'a lue : pensé pour deux membres, limite gardée
telle quelle jusqu'à ce qu'une équipe de trois utilise le kit (`INVENTAIRE.md`,
section 8 ; `modeles/docs/bienvenue.md` et `modeles/docs/outils.md`).

## Ce que contient `modeles/`, bloc par bloc

| Bloc | Fichiers de `modeles/` | État |
|---|---|---|
| **Tronc commun** | `CLAUDE.md`, `README.md`, `LICENCES-TIERCES.md` (mentions des sources sous licence MIT, à garder), `.claude/agents/lecteur.md` (lectures simples sur Haiku), `.claude/agents/lecteur-web.md` (lecture en ligne, sans accès au poste) ; skills `accueillir-un-membre`, `preparer-une-modification`, `corriger-un-bug`, `preparer-la-pr`, `relire-une-pr`, `relecture-structurelle` ; `.github/pull_request_template.md`, `.github/workflows/ci-socle.yml` ; `.pre-commit-config.yaml`, `.gitignore`, `.gitattributes`, `.semgrepignore` ; dans `docs/` : `index-des-documents` (importé par `CLAUDE.md`), `bienvenue`, `plan-et-decisions`, `decisions-produit`, `questions-ouvertes`, `points-a-valider`, `guide-git`, `guide-prompting`, `outils`, `securite`, `journal-des-problemes`, `listes-de-controle` ; test de la forme des descriptions des skills, `.claude/hooks/tests/test_skill_descriptions.py` (rangé avec les tests des hooks, comme dans le projet d'origine) | à jour (lot 5A ; les lots 5B et 5C le complètent) |
| Backend (Python, Django, PostgreSQL) | skills `ecrire-des-tests`, `modeliser-les-donnees` ; `ruff.toml`, `.env.example`, `docker-compose.yml`, `docs/architecture.md`, `.github/workflows/ci-backend.yml` ; dans `backend/` : `pyproject.toml`, `.python-version`, `Dockerfile`, `.dockerignore`, `config/env.py` (fonctions `require_env`), `database/create-app-role.sh` et le modèle de migration des droits, `tests/` (rôle limité, pannes provoquées, vérifications de la base, une base de test par dossier, mêmes données Faker sur le poste et en CI, jeu de données fictif en squelette) ; décisions de mise en œuvre du projet d'origine dans `docs/architecture.md` (saisies sans erreur 500, verrous, réponses à choix, service extérieur, données de démonstration) et méthode de la revue de sécurité complète (`docs/securite.md`, `docs/listes-de-controle.md`) | à jour (lot 5D) |
| Interface (React, TypeScript) | skills `concevoir-un-ecran`, `ecrire-du-typescript`, `verifier-dans-l-application` ; `.claude/launch.json`, `.github/workflows/ci-frontend.yml` ; dans `frontend/` : `package.json`, `.npmrc`, `.node-version`, `eslint.config.js`, `tsconfig.json`, `.prettierrc.json`, `.prettierignore`, `vite.config.ts`, `playwright.config.ts`, `e2e/` (axe, fausse API avec pannes programmées et réponses retenues, aides communes et captures, page d'exemple), `scripts/check-built-css.js` (Tailwind seulement), `.gitignore`, `.gitattributes` ; décisions de mise en œuvre du projet d'origine dans `docs/architecture.md` (client de l'API et session, chargement des écrans, pages et rangement, fenêtres, formulaires et actions) ; risques de l'interface dans `docs/securite.md` | à jour (lot 5E) |
| Pont backend et interface | `backend/config/management/commands/export_openapi.py`, `backend/tests/test_openapi.py`, `frontend/openapi-ts.config.ts` ; étapes « schéma de l'API à jour » de `ci-backend.yml` et « types de l'API à jour » de `ci-frontend.yml` ; règles du schéma exact (`docs/architecture.md`, « Schéma OpenAPI ») ; skill `lancer-la-demo` (démo sur le poste, en squelette) | à jour (lot 5D) ; seulement si les deux modules sont présents |
| Plusieurs entreprises clientes (exige le backend) | rubrique « Isolation des données » de `CLAUDE.md` ; dans `backend/` : `tenants/` (locataire, modèle de base et manager filtrés, locataire courant et son middleware, Row-Level Security et ses migrations, création d'un locataire, service de visibilité à adapter) et `tests/tenants/` (tests à adapter : contexte, écritures vérifiées, Row-Level Security, visibilité) ; `accounts` et `records` dans `known-first-party` de `ruff.toml` ; section « Isolation entre locataires » de `docs/architecture.md`, lignes du module dans `docs/securite.md` | à jour (lot 3B) |
| Données personnelles | `docs/conformite.md`, rubrique « Sécurité et données personnelles » de `CLAUDE.md`, cases « avant le pilote » de `docs/listes-de-controle.md` (journaux, cache, droits des personnes), section « Journal d'audit : lectures et refus » de `docs/architecture.md` | à jour (lot 5D) ; `check_personal_data.py` est dans le module « conversations et jetons » |
| Conversations et jetons | skill `archiver-les-conversations` (export à nom stable, nettoyage, recherche de données personnelles, comptage des jetons par branche et chaque semaine, pilote de fusion des archives `merge_archives.py` et son contrôle avant écriture, mesure des lectures `measure_reads.py`, tests), bloc du pilote de `.gitattributes`, `.claude/settings.json` (permissions), `.rgignore`, `docs/archives/conversations/`, `docs/consommation-ia/tarifs.csv` et `modele-audit.md`, `.github/workflows/ci-skills.yml` | à jour (lot 5B) ; exige le pilote de fusion réglé sur chaque poste, et GitHub et `gh` pour le coût par PR |
| Reprise d'un logiciel existant | rubrique « Reprise d'un logiciel existant » de `CLAUDE.md` (inventaire, défauts datés), vérification ciblée du skill `preparer-une-modification`, phrase du module dans le mode d'emploi de `docs/points-a-valider.md`, exclusions `legacy/` (`.pre-commit-config.yaml`, `ruff.toml`, `.semgrepignore`) | à jour (lot 5D) |
| Veille | skill `revue-des-ressources` ; outils de la transcription et des images dans le tableau de `docs/outils.md` (dont il suit la grille), risque de la bibliothèque d'images dans `docs/securite.md` | à jour (lot 5E) ; images aux changements de plan et consignes de lecture des images à l'essai (29/11/2026) |
| PR empilées | skill `completer-une-pr-empilee` (mise à jour par fusion) ; contrôle de la pile `stack_status.py` et liste des autres branches à récupérer `branch_copies.py`, rangés dans le dossier du skill `archiver-les-conversations` ; rubrique « PR empilées » de `docs/guide-git.md` ; réservation de la pile (section 7 du skill `preparer-une-modification`, section « Réservation de la pile » de `docs/outils.md`, étiquettes `en-preparation` et `pile-parallele` à créer sur GitHub) ; réglage GitHub « Automatically delete head branches » (`docs/guide-git.md`, « 8. Fusionner ») | à jour (lot 5B) ; exige le dossier du skill `archiver-les-conversations` |
| Garde-fous de Claude Code | `.claude/hooks/` : `conversation_guard.py` (avertissement « une conversation par sujet », rappel du comptage des jetons), `stack_guard.py` (vérification de la version au démarrage, plusieurs hauts, autres branches à récupérer, pilote des archives non réglé), `welcome.py` (nouveautés de `docs/bienvenue.md` au démarrage, contrôle au commit de sa longueur et des PR citées dans « Où en est le projet »), `project_guard.py` (dossier du projet au démarrage), `skill_reminder.py` (rappel du skill attendu), `push_guard*.py` (refus à Claude des envois vers `main`, des fusions et, en mode boosté, de tout envoi forcé), `turn_guard.py` (contrôles de fin de tour : format, rapport d'une session lancée), `pr_followup.py` et `pr_followup_guard.py` (suite de l'ouverture d'une PR), `hook_support.py` (outils communs), `tests/` ; bloc `hooks` de `.claude/settings.json` ; bloc local de `.pre-commit-config.yaml` (`welcome.py check`) ; sections du même nom de `docs/outils.md` ; risque des hooks dans `docs/securite.md` | à jour (lot 5C) ; `stack_guard.py` exige le module « PR empilées » ; les règles de `skill_reminder.py` visent le module backend |
| Mode boosté et avancée express (à l'essai) | skills `travailler-en-mode-booste` et `avancer-en-express` ; `docs/plans-boost/README.md` ; sections « Mode boosté » et « Avancée express » de `docs/outils.md` ; exceptions de `CLAUDE.md` (qui renvoient aux skills) | à jour (lot 5C), à l'essai ; le mode boosté exige les modules « garde-fous de Claude Code » et « PR empilées », l'avancée express seule n'exige rien |
| Pause avant la limite d'usage (à l'essai) | skill `pause-avant-limite` ; sa ligne du tableau « Procédures » de `CLAUDE.md` et sa ligne de `docs/questions-ouvertes.md` | ajouté le 26/11/2026, à l'essai, né hors du projet d'origine (`INVENTAIRE.md`, section 8) ; n'exige aucun module, mais l'application de bureau Claude (lecture de l'usage, tâches planifiées) |
| Choix du modèle et de l'effort (à l'essai) | `docs/choix-des-modeles.md` (modèle et effort de chaque rôle, phrases de consigne, vérification croisée avant fusion, protocole d'un second essai) ; sa puce de `CLAUDE.md` (« Façon de travailler »), son paragraphe de `docs/guide-prompting.md` (« Sous-agents »), ses lignes de `docs/index-des-documents.md` et de `docs/questions-ouvertes.md` | ajouté le 29/11/2026, à l'essai, né hors du projet d'origine (`INVENTAIRE.md`, section 8) ; n'exige aucun module ; prix et capacités des modèles au 03/11/2026, à revoir à chaque nouveau modèle |
| Nettoyage de projet (à l'essai) | skill `nettoyer-le-projet` (partie projet : copies de travail, branches locales et distantes, caches ; partie poste : `Temp`, caches des outils, Docker) et son script d'inventaire en lecture seule `inventaire.sh` ; sa ligne du tableau « Procédures » de `CLAUDE.md` et sa ligne de `docs/questions-ouvertes.md` | ajouté le 29/11/2026, à l'essai, né hors du projet d'origine (`INVENTAIRE.md`, section 8) ; n'exige aucun module ; Git Bash ; `gh` pour l'état des PR, l'application de bureau Claude pour les sessions (sans elles, ces étapes se sautent) |
| Orchestration de sous-sessions (à l'essai) | `docs/orchestrer-des-sessions.md` (sous-agent, sous-session ou session indépendante ; brief ; repli quand le lancement est refusé ; suivi et vérification ; recette lourde en sous-agent ; pièges) ; skill `cloturer-session` et ses trois références ; sa puce de `CLAUDE.md` (« Façon de travailler ») et sa ligne du tableau « Procédures », ses deux paragraphes de `docs/guide-prompting.md`, ses lignes de `docs/index-des-documents.md` et de `docs/questions-ouvertes.md` | ajouté le 29/11/2026, à l'essai, né hors du projet d'origine (`INVENTAIRE.md`, section 8) ; n'exige aucun module, mais l'application de bureau Claude (lancement des sessions, messages, archivage) ; s'appuie, s'ils sont installés, sur les modules « choix du modèle et de l'effort », « pause avant la limite d'usage » et « nettoyage de projet » |

**Dépendances entre ces modules.** Le mode boosté ne tient pas sans le hook de
garde (`push_guard.py`), qui en vérifie le cadre ; ce hook, lui, sert seul : il
refuse à Claude les envois vers `main` et les fusions. `stack_guard.py` lance le
contrôle de la pile du module « PR empilées » (`stack_status.py`) : sans ce
module, retirer `stack_guard.py`, son test et son entrée `SessionStart` de
`.claude/settings.json`. Le résumé des nouveautés de `docs/bienvenue.md` au
démarrage passe par `stack_guard.py` : il suit le même sort. Le contrôle au commit
de `docs/bienvenue.md` (`.pre-commit-config.yaml`) appelle `welcome.py`, qui
n'importe que `hook_support.py` : sans le module « garde-fous », garder ces deux
fichiers, ou retirer ce bloc. Les règles de `skill_reminder.py` visent le module
backend (dossiers de `CODE_FOLDERS`) : sans backend, retirer ce hook, son test,
ses deux entrées `PostToolUse` de `.claude/settings.json`, la section « Rappel du
skill attendu » de `docs/outils.md` et sa mention dans `CLAUDE.md` (« Structure
du dépôt »). Sans le module
« conversations et jetons », la suite de
l'ouverture d'une PR (`pr_followup_guard.py`) exige quand même l'archive et les
jetons : les inscrire dans la description de chaque PR par les cases
« - [ ] Sans objet — archive » et « - [ ] Sans objet — jetons » (skill
`preparer-la-pr`, section 6). L'avancée express seule n'exige aucun hook. Les hooks
demandent uv, Python 3.12 et Claude Code 2.1.295 ou plus sur chaque poste.

## Installer le kit dans un nouveau projet

1. **Copier les modèles** à la racine du nouveau dépôt, fichiers cachés compris
   (`.claude/`, `.github/`, `.gitignore`…), depuis Git Bash :

   ```bash
   cp -r <dossier du kit>/modeles/. <dossier du nouveau dépôt>/
   ```

2. **Retirer ce qui ne sert pas au projet**, selon son type :

   | Type de projet | Garder | Retirer |
   |---|---|---|
   | Tout projet (bibliothèque, scripts, outil interne) | le tronc commun | les autres blocs du tableau ci-dessus ; dans `CLAUDE.md`, les rubriques « Architecture », « Structure du dépôt », « Isolation des données », « Sécurité et données personnelles », « Tests » et « Reprise d'un logiciel existant », à réécrire en quelques lignes pour le projet |
   | Site internet sans base de données | le tronc commun ; le module interface | comme ci-dessus ; le module backend et le pont ; le bloc ruff de `.pre-commit-config.yaml`, la partie Python de `.gitignore`, `p/python` et `p/django` dans `ci-socle.yml` ; le relais vers le backend dans `frontend/vite.config.ts` ; la configuration `backend` de `.claude/launch.json` ; les adresses de connexion de `frontend/e2e/fakeApi.ts` si le site n'en a pas |
   | Application web de gestion (Django, PostgreSQL, React) | tout ; « plusieurs entreprises clientes » et « reprise d'un logiciel existant » seulement si le projet en a besoin | les rubriques de `CLAUDE.md` et les exclusions `legacy/` des modules non retenus ; sans plusieurs entreprises clientes : `backend/tenants/`, `backend/tests/tenants/`, `accounts` et `records` de `ruff.toml`, la section « Isolation entre locataires » de `docs/architecture.md` et les lignes du module dans `docs/securite.md` |

   Les fichiers d'un module sont dans son dossier (`backend/`, `frontend/`), ou
   portent son nom (`ci-backend.yml`, `ci-frontend.yml`). Les lignes propres à un
   module dans un fichier commun sont repérées par un commentaire (`.gitignore`,
   `.pre-commit-config.yaml`, `.semgrepignore`, `docker-compose.yml`, `CLAUDE.md`,
   `docs/architecture.md`, `docs/securite.md`), ou par la mention du module
   (`docs/index-des-documents.md`, importé dans chaque conversation : y retirer
   les lignes des documents absents). Dans le tableau « Procédures » de
   `CLAUDE.md`, ne garder que les skills présents.

   **Modules liés.** Les scripts des modules « conversations et jetons » et « PR
   empilées » partagent le dossier `.claude/skills/archiver-les-conversations/` :
   le pilote de fusion des archives (`merge_archives.py`), que l'export et le
   comptage appellent avant d'écrire, lit le dépôt avec `stack_check.py`, que le
   contrôle de la pile (`stack_status.py`) réutilise, et leurs tests sont communs.
   Sans le module « PR empilées » : retirer le skill `completer-une-pr-empilee`,
   `stack_status.py`, `branch_copies.py` et `tests/test_stack_status.py`, la
   rubrique « PR empilées » de
   `docs/guide-git.md`, la section « Réservation de la pile » de `docs/outils.md`
   et les étapes marquées « PR empilées » des skills et de `CLAUDE.md`. Le module
   « PR empilées » ne se garde pas sans ce dossier ; garder
   alors tout le dossier, `ci-skills.yml` compris, même si l'équipe n'archive pas
   ses conversations.

   Sans le module « garde-fous de Claude Code » : retirer aussi le mode boosté (il
   en dépend), `.claude/hooks/` sauf `tests/test_skill_descriptions.py` (tronc
   commun, ne dépend d'aucun hook : le garder seul dans ce dossier, sans
   `conftest.py` ni `guard_helpers.py`, lancé par `ci-skills.yml` s'il est gardé,
   sinon à la main avec pytest), le bloc `hooks` de `.claude/settings.json`, et les
   paragraphes et sections marqués de ce module (`CLAUDE.md`, `docs/outils.md`,
   `docs/securite.md`, `docs/guide-git.md`, section 6 de `preparer-la-pr`). Sans le
   module « mode boosté et avancée express » : retirer ses deux skills,
   `docs/plans-boost/`, ce qui le cite dans `CLAUDE.md` (« Structure du dépôt »,
   « Interdits », « Git », « Façon de travailler », « Procédures »), ses sections de
   `docs/outils.md`, ses passages de `docs/guide-prompting.md`, `docs/guide-git.md`
   et `preparer-la-pr`, et ses trois lignes de `docs/questions-ouvertes.md` ; le
   hook `push_guard.py` reste utile seul. Avancée express seule : garder
   `avancer-en-express`, retirer le reste du mode boosté. Pour garder le contrôle
   au commit de `docs/bienvenue.md` sans le module « garde-fous », garder aussi
   `.claude/hooks/welcome.py` et `hook_support.py` ; sinon, retirer le bloc local
   de `.pre-commit-config.yaml`. Sans le module « pause avant la limite d'usage » :
   retirer le skill `pause-avant-limite` et ses lignes de `CLAUDE.md`
   (« Procédures ») et de `docs/questions-ouvertes.md`. Sans le module « choix du
   modèle et de l'effort » : retirer `docs/choix-des-modeles.md` et ses lignes de
   `CLAUDE.md` (« Façon de travailler »), de `docs/guide-prompting.md`
   (« Sous-agents »), de `docs/index-des-documents.md` et de
   `docs/questions-ouvertes.md`. Sans le module « nettoyage de projet » : retirer
   le dossier du skill `nettoyer-le-projet` et ses lignes de `CLAUDE.md`
   (« Procédures ») et de `docs/questions-ouvertes.md`. Sans le module
   « orchestration de sous-sessions » : retirer `docs/orchestrer-des-sessions.md`,
   le dossier du skill `cloturer-session`, et leurs lignes de `CLAUDE.md`
   (« Façon de travailler », « Procédures »), de `docs/guide-prompting.md` (deux
   paragraphes), de `docs/index-des-documents.md` et de
   `docs/questions-ouvertes.md`.

3. **Traiter les repères `<à adapter : …>`** (liste plus bas). Pour les retrouver :

   ```bash
   git grep -n "<à adapter"
   ```

4. **Mettre la date du jour** à la place de `JJ/MM/AAAA` dans chaque document de
   `docs/`.
5. **Installer les hooks** sur chaque poste : `pip install pre-commit`, puis
   `pre-commit install`. Lancer une fois `pre-commit run --all-files`.
6. **Démarrage progressif de la CI.** Garder d'abord `ci-socle.yml` seul (jobs
   `pre-commit` et `semgrep`) : c'est le seul fichier qui passe dans un dépôt encore
   vide. Mettre de côté `ci-backend.yml` et `ci-frontend.yml`, qui échouent tant
   que leur dossier n'est pas initialisé (étapes 7 et 8), et les remettre dans la PR
   qui crée ce dossier. `ci-skills.yml` (module « conversations et jetons ») passe
   dès le départ : il ne dépend pas du backend, ses scripts sont fournis par le
   kit. Chaque vérification ajoutée est prouvée par un essai qui échoue (skill
   `preparer-la-pr`).
7. **Initialiser le backend** (module backend), depuis `backend/` :
   `uv run --with "django>=5.2,<5.3" django-admin startproject config .` crée
   `manage.py` et `config/` sans toucher aux fichiers du kit ; puis `uv lock`.
   Dans `config/settings.py`, lire chaque variable avec `config/env.py` (exemple
   en tête de ce fichier : deux comptes de la base, `config` dans
   `INSTALLED_APPS`). Déclarer l'API dans `config/api.py` (objet `api`, Django
   Ninja), que lisent la commande `export_openapi` et `tests/test_openapi.py` ;
   sans le pont avec l'interface, retirer ces deux fichiers. Copier
   `database/migrations/app_account_privileges.py` comme migration de la première
   app, puis le supprimer. Compléter `tests/fake_tenant.py`. Avec le module
   « plusieurs entreprises clientes » : ajouter `tenants` à `INSTALLED_APPS` et
   `tenants.middleware.CurrentTenantMiddleware` à `MIDDLEWARE`, créer les apps
   `accounts` (utilisateurs héritant de `TenantScopedModel`) et celle des données
   métier (`records` dans les exemples), puis adapter les tests de `tests/tenants/`. Décrire le démarrage
   dans le `README` (« Démarrer l'application »). Les tests de `tests/` passent
   alors contre la base de `docker compose up -d db`, migrée par
   `python manage.py migrate --database owner`.
8. **Initialiser l'interface** (module interface), depuis `frontend/` : créer
   `index.html`, `src/main.tsx` et `src/styles/index.css` (système de design),
   puis `npm install` pour produire `package-lock.json`, à committer. Avec
   Tailwind, `src/styles/index.css` commence par `@import "tailwindcss"
   source("..");`, qui limite la recherche des classes à `src/` : sinon Tailwind
   lit aussi les exemples de classes arbitraires de `eslint.config.js` et de
   `scripts/check-built-css.js`, et le contrôle du CSS construit échoue. Avec le
   backend, le pont s'amorce par `python manage.py export_openapi --output
   ../frontend/openapi.json`, puis `npm run api:generate`.
9. **Application de bureau Claude** : `.claude/launch.json` lance le backend et
   l'interface pour le navigateur intégré. Il appelle `uv` et `npm` par leur nom :
   si l'application ne les trouve pas, mettre leur chemin complet sur son poste,
   sans le committer. Son port du backend (8000) est celui de `APP_PORT` dans
   `.env.example` : changer les deux ensemble. Lancer le backend soit par lui,
   soit par `docker compose up`, pas les deux : ils prendraient le même port.
10. **Première conversation avec Claude Code**, ouverte dans le dossier du dépôt : il
   suivra le skill `accueillir-un-membre` (prénom, niveau, préférences).
11. **Si le module « conversations et jetons » est gardé** : pilote de fusion des
   archives réglé sur chaque poste, après accord du membre (deux commandes
   `git config`, skill `archiver-les-conversations`, section 2 : sans lui, les
   scripts refusent d'écrire) ; `gh` installé et connecté (coût par PR,
   `--by-branch`) ; réglages personnels de chaque membre, hors du dépôt
   (`"cleanupPeriodDays": 3650` dans `~/.claude/settings.json` ; liste de mots à
   masquer, skill `archiver-les-conversations`, section 3) ; essai de `.rgignore`
   (`docs/outils.md`, « Conversations avec Claude Code ») ; et tarifs de
   `docs/consommation-ia/tarifs.csv` à vérifier sur la page officielle d'Anthropic
   (relevés le 12/11/2026).
12. **Vérifier les versions figées** (hooks, actions GitHub, outils de la CI, image
   Python et `uv` du `Dockerfile`, Node de `frontend/.node-version`, paquets de
   `frontend/package.json`, date `exclude-newer` de `backend/pyproject.toml`) :
   elles sont celles du projet d'origine au 17/11/2026. Les mettre à jour dans une
   PR `chore`, avec des versions publiées depuis au moins deux semaines.

## Mettre en place un dépôt d'accueil (à l'essai)

Un dépôt d'accueil est un dépôt personnel, un par poste, à côté des autres dépôts.
On y ouvre Claude Code pour s'orienter entre ses dépôts, les lire et les comparer,
préparer une demande et tenir la documentation du poste. Il dit, pour chaque
dépôt, quels outils du kit il a et dans quelle version, et range les outils
personnels (skills communs à tous ses dépôts) en une seule copie, liée dans
`~/.claude`.

Différence avec l'idée d'origine (sources de `accueil/README.md`) : on n'y modifie
jamais un autre dépôt. Chaque modification se fait dans une session ouverte dans
le dépôt concerné, la seule où ses règles, ses skills et ses hooks s'appliquent ;
les dépôts d'équipe gardent leur copie des outils du kit.

Mise en place : `accueil/README.md`, « Mise en place ». Le modèle a ses propres
repères `<à adapter : …>` (12 lignes dans 6 fichiers : `git grep -c "<à adapter"
-- accueil`). Entré le 29/11/2026, premier usage sur un poste le même jour
(`INVENTAIRE.md`, section 8).

## Les repères à adapter

147 lignes à repère dans 64 fichiers de `modeles/`. Pour les compter :

```bash
git grep -c "<à adapter" -- modeles
```

| Fichier | Lignes | Ce qu'il faut décider |
|---|---|---|
| `CLAUDE.md` | 18 | Nom et contexte du projet, ligne rouge produit, parties de l'application, versions de la stack, dossiers du dépôt, isolation entre locataires (garder ou retirer), rôles, locale de Faker, donnée sensible tracée au journal, langues, acronymes du métier, qui relit et qui fusionne, reprise d'un logiciel existant, skills des modules installés. |
| `README.md` | 6 | Nom et objet du projet, système des postes, outils et versions, commandes de démarrage, langue des commits. |
| `docs/plan-et-decisions.md` | 5 | Le projet, l'équipe, le positionnement, les modules, les étapes fonctionnelles. |
| `.claude/skills/concevoir-un-ecran/SKILL.md` | 5 | Décision d'apparence, maquette de référence et description des écrans, surfaces de l'application, jetons du système de design, forme des erreurs de l'API. |
| `docs/architecture.md` | 4 | Vue d'ensemble, identifiant de locataire, première ligne du format des décisions, sauvegardes. |
| `docs/outils.md` | 8 | Compte et plan GitHub, outils des postes, ce que l'offre Claude de l'équipe montre des jetons, durée mesurée des tests, outils propres au projet ; nom de la liste personnelle des dossiers de conversations, interrupteur des contrôles de fin de tour, dossiers surveillés par le rappel du skill attendu. |
| `docs/points-a-valider.md` | 4 | Le responsable métier, les sections et leurs lettres, les premières lignes des deux tableaux. |
| `docs/securite.md` | 4 | Mesures en place, limites connues, risques connus, protection de la branche principale. |
| `.claude/skills/ecrire-du-typescript/SKILL.md` | 3 | Noms des fichiers communs de l'interface, formes de l'API, langue de mise en forme des montants et des dates. |
| `docs/consommation-ia/modele-audit.md` | 3 | Résumé, leviers et limites d'un audit des jetons, une fois fait. |
| `docs/bienvenue.md` | 3 | Nom du projet, le projet en trois phrases, les lignes des étapes. |
| `docs/decisions-produit.md` | 3 | Rôles, connexion et comptes, fonctionnalités. |
| `docs/guide-git.md` | 4 | Qui relit quoi, qui fusionne, réglage « Automatically delete head branches » à activer, si l'équipe retient les PR empilées. |
| `.claude/skills/ecrire-des-tests/SKILL.md` | 2 | Services extérieurs à simuler, règles de visibilité à tester. |
| `.env.example` | 2 | Préfixe et liste des variables ; garder ou retirer les variables de connexion et de sessions. |
| `docker-compose.yml` | 2 | Préfixe des variables ; variables transmises au backend. |
| `backend/pyproject.toml` | 2 | Nom, description et versions minimales ; date `exclude-newer`. |
| `backend/tests/fake_tenant.py` | 2 | Modèles, rôles et données du jeu fictif ; nom « tenant ». |
| `docs/listes-de-controle.md` | 3 | Étapes fonctionnelles ; une case par correction de la revue de sécurité complète, une fois faite ; le dernier repère est une case qui rappelle de traiter tous les autres. |
| `docs/questions-ouvertes.md` | 2 | Avec qui trancher les deux premières questions. |
| `.claude/skills/verifier-dans-l-application/SKILL.md` | 1 | Commande qui crée les données fictives de démonstration. |
| `.claude/skills/lancer-la-demo/SKILL.md` | 8 | Adresses de la démo, services de `docker-compose.yml`, requête qui compte les comptes fictifs, commande des données de démonstration, adresse de connexion, ports, mémoire constatée sur les postes, services à arrêter sans les bases (pont backend et interface). |
| `.github/workflows/ci-socle.yml` | 1 | Listes de règles de Semgrep, selon les langages du dépôt. |
| `.github/workflows/ci-backend.yml` | 1 | Variables du job, alignées sur les réglages ; étape du schéma de l'API (pont). |
| `.github/workflows/ci-frontend.yml` | 1 | Étape des types de l'API (pont). |
| `backend/Dockerfile` | 1 | Dernière version corrective de Python 3.12. |
| `backend/config/management/commands/export_openapi.py` | 1 | Module qui déclare l'API ; corrections éventuelles du schéma. |
| `backend/database/create-app-role.sh` | 1 | Préfixe des variables. |
| `backend/database/migrations/app_account_privileges.py` | 1 | App dont dépend la migration des droits. |
| `backend/tests/conftest.py` | 1 | Langue des données fictives. |
| `backend/tests/test_fake_tenant.py` | 1 | Test de ce que crée le jeu fictif. |
| `backend/tests/test_openapi.py` | 1 | Tests du schéma contre les modèles et de vrais appels, si le schéma est corrigé. |
| `frontend/vite.config.ts` | 1 | Variable du port du backend ; relais à retirer sans backend. |
| `frontend/e2e/fakeApi.ts` | 1 | Adresses de connexion, type de la personne connectée, personne attendue et mot de passe provisoire (gardés ou retirés), adresses des écrans. |
| `frontend/e2e/pages.spec.ts` | 1 | Pages du projet et leur titre, lien d'évitement. |
| `frontend/e2e/screens.ts` | 1 | Libellés du formulaire de connexion, de la fenêtre de reconnexion et du changement de mot de passe. |
| `.pre-commit-config.yaml` | 1 | Exclusions `^legacy/` à retirer s'il n'y a pas de code repris. |
| `ruff.toml` | 1 | Dossiers des projets Python du dépôt. |
| `docs/conformite.md` | 1 | Réglementations du secteur. |
| `.claude/skills/archiver-les-conversations/redaction.py` | 1 | Nom du fichier personnel de mots à masquer. |
| `.claude/skills/archiver-les-conversations/count_tokens.py` | 2 | Nom de la liste personnelle des dossiers de conversations ; dossier du repère du dernier comptage (même nom dans `conversation_guard.py`). |
| `.claude/skills/archiver-les-conversations/SKILL.md` | 1 | Abonnement Claude de l'équipe (coût des jetons hypothétique). |
| `.claude/skills/archiver-les-conversations/merge_archives.py` | 1 | Nom du pilote de fusion des archives (`DRIVER_NAME`), le même que dans `.gitattributes` et les deux commandes `git config` du skill (section 2). |
| `.claude/skills/archiver-les-conversations/measure_reads.py` | 1 | Dossiers du code serveur pour le rapport « skill attendu ouvert ». |
| `.gitattributes` | 1 | Nom du pilote de fusion des archives, le même que `DRIVER_NAME` (module « conversations et jetons »). |
| `.github/workflows/ci-skills.yml` | 1 | Versions de pytest, de mypy et de Faker, identiques à celles du skill d'archivage. |
| `backend/tenants/services/visibility.py` | 1 | Modèles, rôles et règle de visibilité ; emplacement du service. |
| `backend/tests/tenants/test_tenant_scoped_models.py` | 1 | Modèles d'exemple et leurs champs, attributs du jeu fictif. |
| `backend/tests/tenants/test_row_level_security.py` | 1 | Tables attendues, tables où l'on ne fait qu'ajouter, table des deux tests en SQL brut. |
| `backend/tests/tenants/test_visibility.py` | 1 | Rôles, attributs du jeu fictif, emplacement du service. |
| `.claude/hooks/conversation_guard.py` | 3 | Nom de la variable du seuil personnel ; nom du dossier d'état ; dossier du repère du dernier comptage, même nom que dans `count_tokens.py` (module garde-fous). |
| `.claude/hooks/push_guard.py` | 2 | Étiquette et phrases du mode boosté, si besoin (module garde-fous). |
| `.claude/hooks/push_guard_plan.py` | 1 | Nom du dossier d'état (module garde-fous). |
| `.claude/hooks/pr_followup.py` | 1 | Nom du dossier d'état de la suite des PR (module garde-fous). |
| `.claude/hooks/turn_guard.py` | 1 | Nom de l'interrupteur des contrôles de fin de tour (module garde-fous). |
| `.claude/hooks/stack_guard.py` | 1 | Nom du pilote de fusion des archives, le même que `DRIVER_NAME` de `merge_archives.py` (module garde-fous). |
| `.claude/hooks/welcome.py` | 1 | Nom du dossier d'état des lectures de `docs/bienvenue.md` (module garde-fous). |
| `.claude/hooks/skill_reminder.py` | 2 | Dossiers du code serveur surveillés (`CODE_FOLDERS`, même choix que dans `measure_reads.py`), et les chemins de son test ; nom du dossier d'état (module garde-fous). |
| `.claude/skills/avancer-en-express/SKILL.md` | 1 | Calculs sensibles du métier, dans la grille (module mode boosté). |
| `.claude/skills/travailler-en-mode-booste/SKILL.md` | 3 | Fichiers générés et leurs commandes, outils du projet, fichier de la CI (module mode boosté). |
| `docs/plans-boost/README.md` | 2 | Fichiers générés et outils du projet, dans le modèle de plan (module mode boosté). |
| `docs/choix-des-modeles.md` | 3 | Plafonds du second essai, en part de la limite hebdomadaire de Fable : décision, arrêt, essai de l'orchestration (module choix du modèle et de l'effort). |
| `.claude/skills/cloturer-session/SKILL.md` | 2 | Fichiers communs que seule l'orchestration modifie ; commandes de lint et de tests (module orchestration de sous-sessions). |
| `.claude/skills/cloturer-session/references/modele-compte-rendu.md` | 1 | Fichiers communs du projet et ce qu'on y reporte d'ordinaire, dans le modèle du compte rendu (module orchestration de sous-sessions). |

`frontend/package.json` et `.claude/launch.json` sont en JSON, qui n'admet pas de
commentaire : leur nom de projet (`projet-frontend`), leurs versions et leurs ports
s'adaptent sans repère.

**Noms génériques employés dans les modèles**, à remplacer si besoin dans tout le
dépôt :

- `tenant_id`, « locataire », `tests/fake_tenant.py` et `make_tenant()` : une
  entreprise cliente parmi plusieurs dans une même installation, et le jeu de
  données fictif des tests ;
- « responsable métier » : la personne qui tranche les questions métier et
  réglementaires (`docs/points-a-valider.md`) ;
- préfixe `APP_` des variables d'environnement, bases `app_ci`, comptes `projet_ci`
  et `projet_app_ci`, image `projet-backend` (CI) ; projets `projet-backend` et
  `projet-frontend` ; service `db` et réseau `app` de `docker-compose.yml` ;
- `legacy/` : dossier du code d'un logiciel repris, en lecture seule ;
- variable `PROJET_CONTEXT_THRESHOLD`, dossiers d'état `projet-conversation-guard`,
  `projet-push-guard`, `projet-pr-followup`, `projet-skill-reminder` et
  `projet-bienvenue` des hooks de Claude Code (module « garde-fous ») ; pilote de
  fusion des archives `projet-archives` (même nom dans `merge_archives.py`,
  `.gitattributes`, le skill d'archivage et `stack_guard.py`) ; étiquette
  « mode boosté » et phrases `mode boosté : go <nom>` et `mode boosté : stop` du
  mode boosté, en français courant, à changer si besoin (repères dans
  `push_guard.py`). Les tests des hooks écrivent ces noms en dur : les changer
  aussi dans `.claude/hooks/tests/`, puis relancer les tests.

## Ce que le kit ne contient pas

**Les modules du lot 3** sont tous dans le kit. Le tronc commun renvoie vers eux :
quand un module n'est pas installé, retirer ses renvois (étape 2).

**Ce que le projet crée lui-même**, en suivant le catalogue :

- le code du backend au-delà des modèles du kit : `manage.py` et `config/`
  (`startproject`), réglages qui lisent leurs variables avec `config/env.py`,
  déclaration de l'API, apps, jeu de données fictif complet ; avec plusieurs
  entreprises clientes, la fonction de la base qui donne le locataire d'un email
  à la connexion (`docs/architecture.md`, « Isolation entre locataires ») ;
- le code de l'interface : `index.html`, `src/` (cadre, client de l'API, système de
  design), `package-lock.json` (par `npm install`) ;
- `backend/uv.lock` (par `uv lock`) ;
- `.gitleaksignore`, à la première fausse alerte du détecteur de secrets
  (`docs/outils.md`, « Limites connues de la CI ») ;
- le hook Git `pre-push` des postes, qui refuse les envois vers `main`
  (`docs/securite.md`).

**Ce qui n'est pas repris du projet d'origine** : son métier, sa ligne rouge, sa
feuille de route, le contenu de ses documents. La liste complète, avec les raisons,
est dans `INVENTAIRE.md`, section 4.

## Origine

Les règles et procédures s'inspirent de ressources publiques, citées dans chaque
skill concerné et dans `BONNES-PRATIQUES.md` (« Sources d'inspiration ») : garder ces
mentions en adaptant les fichiers.

## Licence et auteur

Kit écrit par Theoz, publié par Remedium sous licence MIT (fichier `LICENSE`).
Chacun peut le copier, le modifier et s'en servir, y compris dans un projet
commercial. La seule condition : garder la mention de copyright et le texte de la
licence dans toute copie du kit ou d'une partie substantielle de celui-ci.

Certaines règles sont des traductions proches de ressources elles aussi publiées
sous licence MIT. Leurs mentions de copyright, et celle du kit, sont dans
`modeles/LICENCES-TIERCES.md`, copié avec les modèles : garder ce fichier dans le
projet. Elles valent aussi pour `BONNES-PRATIQUES.md`, qui résume les mêmes
passages.
