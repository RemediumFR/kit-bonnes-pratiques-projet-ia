# <à adapter : nom du projet>

<à adapter : en deux phrases, ce que fait le logiciel et pour qui.>

Les règles du projet (architecture, sécurité, conventions) sont décrites dans
[CLAUDE.md](CLAUDE.md). À lire avant toute contribution.

## Documentation

- [docs/bienvenue.md](docs/bienvenue.md) : à lire en premier, en arrivant sur le projet
  (cinq minutes).
- [docs/plan-et-decisions.md](docs/plan-et-decisions.md) : le projet et la feuille de
  route.
- [docs/index-des-documents.md](docs/index-des-documents.md) : point d'entrée. L'index
  de tous les documents, avec le moment où lire chacun.
- [docs/guide-git.md](docs/guide-git.md) : procédure Git de l'équipe, pas à pas.
- [docs/listes-de-controle.md](docs/listes-de-controle.md) : ce qui doit être vrai à
  chaque étape du projet.
- `.claude/skills/` : procédures de travail que Claude Code suit de lui-même
  (préparer une modification, corriger un bug, préparer une PR…).
- `.claude/skills/<nom>/DEPOT.md` et `.claude/kit.toml` : consignes et paramètres
  propres à ce dépôt, à côté des copies du kit de bonnes pratiques
  ([CLAUDE.md](CLAUDE.md), « Consignes du dépôt » ; `docs/outils.md`,
  « Paramètres du dépôt (kit.toml) »). À l'essai.
- `docs/archives/` : documents historiques, non normatifs.

## Installation du poste

À faire une fois, à l'arrivée dans l'équipe. <à adapter : le système des postes ;
les commandes ci-dessous sont celles de Windows.>

1. **Compte GitHub** : créer un compte sur github.com et activer la double
   authentification (obligatoire pour tous les membres).
2. **Rejoindre l'organisation** via le lien d'invitation envoyé par l'équipe.
3. **Installer les outils** :
   - [Git](https://git-scm.com/download/win) et [VS Code](https://code.visualstudio.com/) ;
   - <à adapter : les outils du projet, chacun avec sa version exacte et l'endroit
     du dépôt qui la fixe (Python, Docker Desktop, Node.js…)> ;
   - GitHub CLI, puis s'y connecter :

     ```powershell
     winget install --id GitHub.cli
     gh auth login
     ```

4. **Cloner le dépôt** dans VS Code : panneau *Source Control* → *Clone Repository*
   → *Clone from GitHub*.
5. **Installer Claude Code**, dans le terminal de VS Code (PowerShell) :

   ```powershell
   irm https://claude.ai/install.ps1 | iex
   ```

   Ouvrir chaque conversation dans le dossier du dépôt : ailleurs, ni `CLAUDE.md`
   ni les skills ne sont chargés.
6. Suivre ensuite « Démarrage en local » ci-dessous : l'étape 2 installe pre-commit.

## Démarrage en local

### 1. Configurer les variables d'environnement

```bash
cp .env.example .env
```

Renseigner chaque valeur de `.env` (chaque variable est documentée dans
`.env.example`). Pour générer un mot de passe :

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Le fichier `.env` ne doit jamais être committé (il est ignoré par Git).

### 2. Activer les vérifications automatiques avant commit

```bash
pip install pre-commit
pre-commit install
```

À chaque `git commit`, pre-commit bloque les commits sur `main`, recherche les
secrets (gitleaks) et contrôle les fichiers, dont la longueur de
`docs/bienvenue.md`. Le premier commit est lent : les outils
sont téléchargés une fois.

### 3. Démarrer l'application

<à adapter : les commandes, dans l'ordre, avec ce qu'on doit voir à chaque étape
(base de données, migrations, serveur, interface), puis les commandes utiles
(journaux, arrêt, remise à zéro des données locales). Avec le module backend :
`docker compose up -d db`, `python manage.py migrate --database owner`, la
procédure pour une base créée avant le compte à droits limités
(`backend/database/create-app-role.sh`, lancé à la main), et, pour une base hors
Docker, les réglages `log_min_error_statement = panic` et
`log_error_verbosity = terse` dans `postgresql.conf`. Avec le module interface :
la version de Node de `frontend/.node-version`, `npm ci`, `npm run dev`, et les
commandes de `ci-frontend.yml`.>

### 4. Lancer les tests des outils de Claude Code

Depuis la racine du dépôt, chaque dossier de tests avec son chemin :

```bash
pytest -p no:cacheprovider -q .claude/hooks/tests
pytest -p no:cacheprovider -q .claude/skills/archiver-les-conversations/tests
```

Le second, avec le module « conversations et jetons », demande Faker (commandes
exactes de la CI : `.github/workflows/ci-skills.yml`). Un `pytest` sans chemin ne
les collecte que si la configuration pytest du dépôt (`pyproject.toml`) les nomme
dans `testpaths` : comparer alors le nombre de tests collectés
(`pytest --co -q`) au total des deux commandes.

Fichiers du tronc commun, quels que soient les modules gardés :
`.claude/hooks/kit_status.py`, `.claude/hooks/hook_support.py` et
`.claude/hooks/kit_rules.py`. La CI (`ci-socle.yml`) les lance pour contrôler
`.claude/kit.toml` et y lire ses règles
Semgrep, même sans le module « garde-fous de Claude Code ».

## Contribuer

- Ne jamais committer sur `main` : une branche par tâche
  (`feat/...`, `fix/...`, `chore/...`, `docs/...`).
- Messages de commit en <à adapter : langue> : `feat(reports): ajoute l'export PDF`.
- Toute fusion dans `main` passe par une pull request, décrite avec le modèle du
  dépôt (scénarios de vérification, choix, risques). Qui relit et qui fusionne :
  `docs/guide-git.md`, « Faire relire ».
