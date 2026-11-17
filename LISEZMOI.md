# Kit de bonnes pratiques — mode d'emploi

Ce kit permet de démarrer un nouveau projet (Python, Django, PostgreSQL, React) avec
la méthode de travail mise au point sur un projet précédent, où le code était écrit
en grande partie par Claude Code.

Dernière mise à jour : 13/11/2026.

| Contenu | À quoi il sert |
|---|---|
| `BONNES-PRATIQUES.md` | Le catalogue : toutes les pratiques, une ou deux lignes chacune, par thème. À lire en premier. |
| `modeles/` | Les fichiers prêts à copier à la racine du nouveau dépôt : règles pour Claude, procédures (skills), configuration, CI, documents. |
| `LISEZMOI.md` | Ce mode d'emploi. |

**Statut.** Ces modèles reprennent l'état du projet d'origine au 12/11/2026. La
plupart de ses pratiques n'avaient pas encore été relues par un autre membre de
l'équipe : à considérer comme une base solide, pas encore éprouvée.

## Installer le kit dans un nouveau projet

1. **Copier les modèles** à la racine du nouveau dépôt, fichiers cachés compris
   (`.claude/`, `.github/`, `.gitignore`…), depuis Git Bash :

   ```bash
   cp -r "/c/Users/HP 2/kit-bonnes-pratiques/modeles/." <dossier du nouveau dépôt>/
   ```

2. **Traiter les repères `<à adapter : …>`** (liste plus bas). Pour les retrouver :

   ```bash
   git grep -n "à adapter"
   ```

3. **Mettre la date du jour** à la place de `JJ/MM/AAAA` dans chaque document de
   `docs/`.
4. **Installer les hooks** sur chaque poste : `pip install pre-commit`, puis
   `pre-commit install`. Lancer une fois `pre-commit run --all-files`.
5. **Démarrer la CI progressivement.** Au début, garder seulement les jobs
   `pre-commit` et `semgrep` de `.github/workflows/ci.yml`. Les jobs `skills` et
   `backend` demandent un dossier `backend/` avec son `uv.lock` (pytest et mypy en
   dépendances de développement) : les ajouter dans la PR qui crée le backend.
   Chaque vérification ajoutée est prouvée par un essai qui échoue (skill
   `preparer-la-pr`).
6. **Première conversation avec Claude Code** : il suivra le skill
   `accueillir-un-membre` (prénom, niveau, préférences, archivage des conversations).
7. **Réglages personnels** de chaque membre, hors du dépôt :
   - `"cleanupPeriodDays": 3650` dans `~/.claude/settings.json`, pour garder les
     conversations sur le poste (archivage et comptage des jetons) ;
   - une liste de mots à masquer dans les archives de conversations :
     `~/.claude/<nom réglé dans MASK_FILE_NAME>` (skill `archiver-les-conversations`,
     section 3).
8. **Vérifier les tarifs** de `docs/consommation-ia/tarifs.csv` sur la page
   officielle des tarifs d'Anthropic avant le premier comptage des jetons (relevés le
   12/11/2026) ; un changement de prix s'ajoute en nouvelle ligne.
9. **Vérifier les versions figées** (hooks, actions GitHub, outils de la CI) : les
   mettre à jour dans une PR `chore`, avec des versions publiées depuis au moins deux
   semaines.

## Les repères à adapter

49 repères au total (`git grep -c "à adapter"` pour les compter).

| Fichier | Repères | Ce qu'il faut décider |
|---|---|---|
| `CLAUDE.md` | 15 | Nom et contexte du projet, ligne rouge produit, parties de l'application, versions de la stack, dossiers du dépôt, isolation entre locataires (garder ou retirer), rôles, locale de Faker, donnée sensible tracée au journal, langues, reprise d'un logiciel existant (garder ou retirer). |
| `docs/plan-et-decisions.md` | 5 | Le projet, l'équipe, le positionnement, les modules, les étapes fonctionnelles. |
| `docs/architecture.md` | 4 | Vue d'ensemble, identifiant de locataire, format des décisions, sauvegardes. |
| `.claude/skills/ecrire-des-tests/SKILL.md` | 3 | Outils de test des droits de la base, services extérieurs à simuler, règles de visibilité à tester. |
| `docs/decisions-produit.md` | 3 | Rôles, connexion et comptes, fonctionnalités. |
| `docs/outils.md` | 3 | Compte et plan GitHub, outils des postes, outils propres au projet. |
| `docs/securite.md` | 3 | Mesures en place, limites connues, risques connus. |
| `docs/bienvenue.md` | 2 | Nom du projet, le projet en trois phrases. |
| `docs/listes-de-controle.md` | 2 | Étapes fonctionnelles ; le second repère est une case qui rappelle de traiter tous les autres. |
| `docs/questions-ouvertes.md` | 2 | Avec qui trancher les deux questions de départ. |
| `.env.example` | 1 | Préfixe et liste des variables, alignés sur `backend/config/settings.py` et la CI. |
| `.github/workflows/ci.yml` | 1 | Variables du job backend, étape du compte limité de la base, second projet éventuel. |
| `.pre-commit-config.yaml` | 1 | Exclusions `^legacy/` à retirer s'il n'y a pas de code repris. |
| `ruff.toml` | 1 | Dossiers des projets Python du dépôt. |
| `docs/conformite.md` | 1 | Réglementations du secteur. |
| `docs/guide-git.md` | 1 | Si l'équipe retient les PR empilées. |
| `.claude/skills/archiver-les-conversations/export_conversations.py` | 1 | Nom du fichier personnel de mots à masquer. |

**Noms génériques employés dans les modèles**, à remplacer si besoin dans tout le
dépôt :

- `tenant_id`, « locataire », `tests/fake_tenant.py` et `make_tenant()` : une
  entreprise cliente parmi plusieurs dans une même installation, et le jeu de
  données fictif des tests ;
- préfixe `APP_` des variables d'environnement, bases `app_ci`, comptes `projet_ci`
  et `projet_app_ci`, image `projet-backend` (CI) ;
- `legacy/` : dossier du code d'un logiciel repris, en lecture seule.

## Ce que le kit ne contient pas

Les modèles citent des fichiers de code qu'il faudra créer avec Claude dans le
nouveau projet, en suivant le catalogue (sections 5 à 9) :

- `backend/config/settings.py` avec ses fonctions `require_env` (une variable absente
  fait refuser le démarrage) ;
- `backend/database/create-app-role.sh` (compte de la base aux droits limités,
  relançable) ;
- `backend/tests/conftest.py`, `tests/fake_tenant.py`, `tests/database_faults.py`
  (outils de test) ;
- le modèle de base multi-locataire et la Row-Level Security, si le projet en a
  besoin ;
- `Dockerfile`, `docker-compose.yml`, `README.md`.

Les skills d'interface (concevoir un écran, vérifier dans l'application, écrire du
TypeScript) n'existaient pas encore dans le projet d'origine : ils sont seulement
prévus dans la liste « Démarrage du frontend ».

## Origine

Les règles et procédures s'inspirent de ressources publiques, citées dans chaque
skill concerné et dans `BONNES-PRATIQUES.md` (« Sources d'inspiration ») : garder ces
mentions en adaptant les fichiers.
