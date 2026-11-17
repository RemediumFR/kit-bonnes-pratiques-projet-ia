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
    environnement de projet (`uv run --no-project`, pytest et mypy en version
    figée dans le fichier), donc sans le module backend. Mêmes commandes sur un
    poste : skill `archiver-les-conversations`, section 6. Un nouveau skill avec
    des scripts Python s'ajoute en étapes à part (chaque dossier a son
    `conftest.py`, et mypy refuse deux modules du même nom dans un seul passage).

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
  les membres qui l'ont choisi, à l'ouverture de chaque PR. Le travail de chaque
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
- **Branche d'archivage et moment** : l'export et le comptage réécrivent des
  fichiers partagés par toutes les PR en ne connaissant que la branche ouverte.
  Avant d'écrire, ils demandent à GitHub (`gh`) les PR ouvertes et refusent si
  l'une d'elles porte des archives ou des comptages absents de la branche
  (`stack_check.py`) ; sans réponse de GitHub, ils refusent aussi. Pas de filtre par
  date de modification des conversations : une copie de dossier la change sans
  changer le contenu, et le bilan compare le contenu. L'archive et le comptage se
  font à l'ouverture de la PR, sous l'accord de publier (skill `preparer-la-pr`,
  section 6) : un seul export par PR, et pas de second échange. Avec le module
  « PR empilées », le même contrôle se fait aussi avant de demander l'accord
  d'envoyer (`stack_status.py`, même dossier), pour reposer la branche avant
  l'ouverture plutôt qu'après.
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
- **Décision** : chaque membre compte, à l'ouverture de chaque PR, les jetons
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
  - ne sont pas comptés : les conversations sur claude.ai (hors Claude Code), ni le
    travail fait sur un poste où le comptage n'est pas lancé ;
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
  - le lien branche → numéro de PR reste hors du script de comptage (`gh pr list`,
    skill `archiver-les-conversations`, section 5) ;
  - `HEAD` et les copies de travail `claude/...` sont regroupées « hors PR » à
    l'affichage, le fichier gardant le nom brut. Aucune PR ne part d'une branche
    `claude/...` : on la renomme au nom de la future PR dès le début.
- **Audit ponctuel** : où part le coût, et quels leviers le réduisent. Méthode dans
  `docs/consommation-ia/modele-audit.md` ; les leçons de l'audit du projet
  d'origine sont dans `docs/guide-prompting.md` (« Niveaux d'effort », repères).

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
| Faker | joke2k, MIT | Retenu | Avec le backend | Données de test fictives, générées sur place, sans appel réseau ; outil de test uniquement |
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
| shadcn/ui | shadcn, MIT | À évaluer | Démarrage du frontend | Base de composants de l'interface |
| npm, avec `frontend/.npmrc` | Fourni avec Node | Retenu | Avec l'interface | Un outil de moins que pnpm, yarn ou bun ; versions exactes, 14 jours minimum, aucun script d'installation |
| Vite, React, TypeScript, Tailwind CSS | Officiels, open source | Retenus | Avec l'interface | Socle de l'interface (`CLAUDE.md`, « Stack ») |
| eslint et typescript-eslint, Prettier | Officiels, open source | Retenus | Avec l'interface | Règles strictes et mise en forme |
| Vitest | vitest-dev, MIT | Retenu | Avec l'interface | Tests des fonctions, sans navigateur |
| Playwright | Microsoft, Apache-2.0 | Retenu | Avec l'interface | Écrans dans un vrai navigateur, aux trois tailles, captures |
| axe-core et `@axe-core/playwright` | Deque, MPL-2.0 | Retenus | Avec l'interface | Contrôle d'accessibilité WCAG A et AA |
| Hey API (`@hey-api/openapi-ts`) et zod | Open source | Retenus | Avec le pont backend et interface | Types et schémas de vérification tirés du schéma de l'API |
| <à adapter : outils propres au projet> | | | | |
