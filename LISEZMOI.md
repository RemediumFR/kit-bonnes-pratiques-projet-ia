# Kit de bonnes pratiques — mode d'emploi

Ce kit permet de démarrer un nouveau projet de logiciel avec la méthode de travail
mise au point sur un projet précédent, où le code était écrit en grande partie par
Claude Code. Il se compose d'un tronc commun, utile à tout projet, et de modules à
prendre à la carte.

Dernière mise à jour : 17/11/2026.

| Contenu | À quoi il sert |
|---|---|
| `BONNES-PRATIQUES.md` | Le catalogue : toutes les pratiques, une ou deux lignes chacune, par thème. À lire en premier. |
| `modeles/` | Les fichiers prêts à copier à la racine du nouveau dépôt : règles pour Claude, procédures (skills), configuration, CI, documents. |
| `INVENTAIRE.md` | D'où vient chaque partie du kit, ce qui reste à écrire, ce qui n'est pas repris et pourquoi. |
| `LISEZMOI.md` | Ce mode d'emploi. |

**Statut.** Le kit est mis à jour en trois lots à partir de l'état du projet
d'origine au 17/11/2026. Le lot 1 (tronc commun et catalogue) est fait. Les modules
présents dans `modeles/` sont encore dans leur état du 12/11/2026 ; ils seront mis à
jour ou créés aux lots 2 et 3 (tableau ci-dessous). La plupart de ces pratiques
n'avaient pas encore été relues par un autre membre de l'équipe du projet d'origine :
une base solide, pas encore éprouvée.

**Hypothèses.** Le kit suppose : GitHub et son outil en ligne de commande (`gh`) ;
un relecteur et un responsable métier ; l'application de bureau Claude ou Claude
Code dans un terminal ; des postes Windows avec Git Bash ; une équipe francophone ;
une feuille de route par étapes.

## Ce que contient `modeles/`, bloc par bloc

| Bloc | Fichiers de `modeles/` | État |
|---|---|---|
| **Tronc commun** | `CLAUDE.md`, `README.md` ; skills `accueillir-un-membre`, `preparer-une-modification`, `corriger-un-bug`, `preparer-la-pr`, `relire-une-pr`, `relecture-structurelle` ; `.github/pull_request_template.md`, `.github/workflows/ci-socle.yml` ; `.pre-commit-config.yaml`, `.gitignore`, `.gitattributes`, `.semgrepignore` ; dans `docs/` : `bienvenue`, `plan-et-decisions`, `decisions-produit`, `questions-ouvertes`, `points-a-valider`, `guide-git`, `guide-prompting`, `outils`, `securite`, `journal-des-problemes`, `listes-de-controle` | à jour (lot 1) |
| Backend (Python, Django, PostgreSQL) | skills `ecrire-des-tests`, `modeliser-les-donnees` ; `ruff.toml`, `.env.example`, `docs/architecture.md` ; job `backend` de `.github/workflows/ci.yml` | état du 12/11, lot 2 |
| Interface (React, TypeScript) | rien encore | à créer, lot 2 |
| Plusieurs entreprises clientes | rubrique « Isolation des données » de `CLAUDE.md` | état du 12/11, lot 3 |
| Données personnelles | `docs/conformite.md`, rubrique « Sécurité et données personnelles » de `CLAUDE.md` | état du 12/11, lot 3 |
| Conversations et jetons | skill `archiver-les-conversations` et ses scripts, `.claude/settings.json`, `docs/archives/conversations/`, `docs/consommation-ia/tarifs.csv` ; job `skills` de `ci.yml` | en retard sur la source, lot 3 |
| Reprise d'un logiciel existant | rubrique « Reprise d'un logiciel existant » de `CLAUDE.md`, exclusions `legacy/` | état du 12/11, lot 3 |
| PR empilées, garde-fous de Claude Code, mode boosté, veille | rien encore ; le tronc commun y renvoie | à créer, lot 3 |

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
   | Site internet sans base de données | le tronc commun ; le module interface quand il existera (lot 2) | comme ci-dessus ; le bloc ruff de `.pre-commit-config.yaml`, la partie Python de `.gitignore`, `p/python` et `p/django` dans `ci-socle.yml` |
   | Application web de gestion (Django, PostgreSQL, React) | tout ; « plusieurs entreprises clientes » et « reprise d'un logiciel existant » seulement si le projet en a besoin | les rubriques de `CLAUDE.md` et les exclusions `legacy/` des modules non retenus |

   Les lignes propres à un module sont repérées par un commentaire dans
   `.gitignore`, `.pre-commit-config.yaml`, `.semgrepignore` et `.gitattributes`.
   Dans le tableau « Procédures » de `CLAUDE.md`, ne garder que les skills présents.

3. **Traiter les repères `<à adapter : …>`** (liste plus bas). Pour les retrouver :

   ```bash
   git grep -n "<à adapter"
   ```

4. **Mettre la date du jour** à la place de `JJ/MM/AAAA` dans chaque document de
   `docs/`.
5. **Installer les hooks** sur chaque poste : `pip install pre-commit`, puis
   `pre-commit install`. Lancer une fois `pre-commit run --all-files`.
6. **Démarrer la CI progressivement.** Garder d'abord `ci-socle.yml` seul (jobs
   `pre-commit` et `semgrep`) : c'est le seul fichier qui passe dans un dépôt encore
   vide. **Supprimer `ci.yml`**, l'ancien fichier unique, qui contient les mêmes
   deux jobs : il reste dans le kit comme source des jobs `skills` et `backend`
   jusqu'aux lots 2 et 3. Ces deux jobs demandent un dossier `backend/` avec son
   `uv.lock` : les recopier dans la PR qui crée le backend. Chaque vérification
   ajoutée est prouvée par un essai qui échoue (skill `preparer-la-pr`).
7. **Première conversation avec Claude Code**, ouverte dans le dossier du dépôt : il
   suivra le skill `accueillir-un-membre` (prénom, niveau, préférences).
8. **Si le module « conversations et jetons » est gardé** : réglages personnels de
   chaque membre, hors du dépôt (`"cleanupPeriodDays": 3650` dans
   `~/.claude/settings.json` ; liste de mots à masquer, skill
   `archiver-les-conversations`, section 3), et tarifs de
   `docs/consommation-ia/tarifs.csv` à vérifier sur la page officielle d'Anthropic
   (relevés le 12/11/2026).
9. **Vérifier les versions figées** (hooks, actions GitHub, outils de la CI) : les
   mettre à jour dans une PR `chore`, avec des versions publiées depuis au moins deux
   semaines.

## Les repères à adapter

68 lignes à repère dans 20 fichiers de `modeles/`. Pour les compter :

```bash
git grep -c "<à adapter" -- modeles
```

| Fichier | Lignes | Ce qu'il faut décider |
|---|---|---|
| `CLAUDE.md` | 18 | Nom et contexte du projet, ligne rouge produit, parties de l'application, versions de la stack, dossiers du dépôt, isolation entre locataires (garder ou retirer), rôles, locale de Faker, donnée sensible tracée au journal, langues, acronymes du métier, qui relit et qui fusionne, reprise d'un logiciel existant, skills des modules installés. |
| `README.md` | 6 | Nom et objet du projet, système des postes, outils et versions, commandes de démarrage, langue des commits. |
| `docs/plan-et-decisions.md` | 5 | Le projet, l'équipe, le positionnement, les modules, les étapes fonctionnelles. |
| `docs/architecture.md` | 4 | Vue d'ensemble, identifiant de locataire, format des décisions, sauvegardes. |
| `docs/outils.md` | 4 | Compte et plan GitHub, outils des postes, durée mesurée des tests, outils propres au projet. |
| `docs/points-a-valider.md` | 4 | Le responsable métier, les sections et leurs lettres, les premières lignes des deux tableaux. |
| `docs/securite.md` | 4 | Mesures en place, limites connues, risques connus, protection de la branche principale. |
| `.claude/skills/ecrire-des-tests/SKILL.md` | 3 | Outils de test des droits de la base, services extérieurs à simuler, règles de visibilité à tester. |
| `docs/bienvenue.md` | 3 | Nom du projet, le projet en trois phrases, les lignes des étapes. |
| `docs/decisions-produit.md` | 3 | Rôles, connexion et comptes, fonctionnalités. |
| `docs/guide-git.md` | 3 | Qui relit quoi, qui fusionne, si l'équipe retient les PR empilées. |
| `docs/listes-de-controle.md` | 2 | Étapes fonctionnelles ; le second repère est une case qui rappelle de traiter tous les autres. |
| `docs/questions-ouvertes.md` | 2 | Avec qui trancher les deux premières questions. |
| `.env.example` | 1 | Préfixe et liste des variables, alignés sur les réglages du backend et la CI. |
| `.github/workflows/ci-socle.yml` | 1 | Listes de règles de Semgrep, selon les langages du dépôt. |
| `.github/workflows/ci.yml` | 1 | Variables du job backend (ancien fichier, à supprimer après recopie). |
| `.pre-commit-config.yaml` | 1 | Exclusions `^legacy/` à retirer s'il n'y a pas de code repris. |
| `ruff.toml` | 1 | Dossiers des projets Python du dépôt. |
| `docs/conformite.md` | 1 | Réglementations du secteur. |
| `.claude/skills/archiver-les-conversations/export_conversations.py` | 1 | Nom du fichier personnel de mots à masquer. |

**Noms génériques employés dans les modèles**, à remplacer si besoin dans tout le
dépôt :

- `tenant_id`, « locataire », `tests/fake_tenant.py` et `make_tenant()` : une
  entreprise cliente parmi plusieurs dans une même installation, et le jeu de
  données fictif des tests ;
- « responsable métier » : la personne qui tranche les questions métier et
  réglementaires (`docs/points-a-valider.md`) ;
- préfixe `APP_` des variables d'environnement, bases `app_ci`, comptes `projet_ci`
  et `projet_app_ci`, image `projet-backend` (CI) ;
- `legacy/` : dossier du code d'un logiciel repris, en lecture seule.

## Ce que le kit ne contient pas

**Ce que le tronc commun cite et qui arrivera avec un module** (lots 2 et 3) : tant
que le module n'est pas là, retirer le renvoi ou le garder comme rappel.

- skills `concevoir-un-ecran`, `ecrire-du-typescript`, `verifier-dans-l-application`
  (interface, lot 2) ;
- skills `completer-une-pr-empilee` et contrôle de la pile (PR empilées, lot 3) ;
- skill `travailler-en-mode-booste` et hooks de Claude Code (garde-fous et mode
  boosté, lot 3) ; skill `revue-des-ressources` (veille, lot 3) ;
- `.rgignore` (conversations et jetons, lot 3) ; `pyproject.toml`, `Dockerfile`,
  `docker-compose.yml` (backend, lot 2).

**Ce que le projet crée lui-même**, en suivant le catalogue :

- le code du backend : réglages avec fonctions `require_env` (une variable absente
  fait refuser le démarrage), script du compte de la base aux droits limités, outils
  de test (`tests/conftest.py`, `tests/fake_tenant.py`, `tests/database_faults.py`),
  modèle de base multi-locataire et Row-Level Security si le projet en a besoin. Des
  modèles prêts à copier sont prévus au lot 2 ;
- `.gitleaksignore`, à la première fausse alerte du détecteur de secrets
  (`docs/outils.md`, « Limites connues de la CI ») ;
- le hook Git `pre-push` des postes, qui refuse les envois vers `main`
  (`docs/securite.md`).

**Ce qui n'est pas repris du projet d'origine** : son métier, sa ligne rouge, sa
feuille de route, le contenu de ses documents. La liste complète, avec les raisons,
est dans `INVENTAIRE.md`, section 4.

**En attente.** La section « Publication » du skill `preparer-la-pr` est une version
courte : l'ordre de publication définitif est en cours de réécriture dans le projet
d'origine (`INVENTAIRE.md`, sections 8 et 10).

## Origine

Les règles et procédures s'inspirent de ressources publiques, citées dans chaque
skill concerné et dans `BONNES-PRATIQUES.md` (« Sources d'inspiration ») : garder ces
mentions en adaptant les fichiers.
