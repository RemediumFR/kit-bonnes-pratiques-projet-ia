---
name: lancer-la-demo
description: "À suivre quand un membre veut utiliser l'application sur son poste en mode démo (données fictives), quand la connexion à la démo échoue, ou pour tout arrêter et libérer la mémoire. Jamais le mot de passe tapé par Claude, jamais de données effacées."
---

Avant tout : lire le fichier `DEPOT.md` du dossier de ce skill, s'il existe. Il porte
les consignes propres à ce dépôt : elles complètent ce skill ou en remplacent des
points, et priment sur lui en cas de désaccord (`CLAUDE.md`, « Consignes du dépôt »).

# Lancer la démo

Modules backend et interface (squelette à adapter au projet).

Pour **utiliser** l'application sur son poste : cliquer, montrer, explorer.
Prouver un écran avant une PR, c'est autre chose : skill
`verifier-dans-l-application`. Les commandes viennent du `README.md`
(« Démarrer l'application ») ; si elles divergent, le `README` fait foi et ce
skill est à corriger.

Né, dans le projet d'origine, d'une démo qui a buté sur trois pièges à la suite :
des migrations non appliquées, un `migrate` sans le compte propriétaire, et un
comptage des données faussé par la Row-Level Security. Un problème de démo qui
demande plusieurs pistes va au journal des problèmes
(`docs/journal-des-problemes.md`).

Ce que donne la démo :

| Adresse | Quoi |
|---|---|
| `http://127.0.0.1:5173` | l'interface (`npm run dev`) |
| autres adresses de la démo : valeur du dépôt « adresses », dans `DEPOT.md` (backend, pages servies par le backend, autres services), avec ce que chacune montre | |

Toutes utilisent les mêmes comptes fictifs et la même base locale.

## Règles

- Données fictives uniquement (commande des données de démonstration, Faker).
  Jamais de donnée réelle, même pour « voir comment ça rend ».
- **Le mot de passe, c'est le membre qui le tape**, dans le terminal (commande
  des données de démonstration) comme dans le navigateur. Claude ne le demande
  pas, ne le lit pas, ne l'écrit nulle part. Il est propre à chaque poste :
  celui d'un autre membre ne vaut que s'il a tapé le même.
- **Jamais `docker compose down -v`** ni suppression de volume : `-v` efface la
  base. Arrêter, c'est `docker compose stop`.
- Rien n'est exposé hors du poste : les ports écoutent sur `127.0.0.1`
  (`CLAUDE.md`, « Interdits »).
- Chaque commande se lance seule, et son résultat est lu avant la suivante.

## 1. Partir du bon code

`git fetch`, puis vérifier qu'on est sur le haut de la pile (module « PR
empilées » :
`uv run --no-project --python 3.12 python .claude/skills/archiver-les-conversations/stack_status.py` ;
sans ce module, sur `main` à jour). La démo montre le code du dossier : sur une
branche basse, des écrans récents manquent. Le signaler au membre ; il choisit
de continuer ou de changer de branche (jamais de changement de branche sans son
accord, des fichiers non suivis pouvant bloquer ou être écrasés).

## 2. Démarrer le backend

Docker Desktop doit être ouvert (sinon `docker compose` répond qu'il ne trouve
pas le moteur : demander au membre de l'ouvrir et d'attendre la baleine fixe).

```bash
docker compose up -d --build
```

`--build` reconstruit l'image si les dépendances Python (`pyproject.toml`) ont
changé ; sinon le cache la rend presque instantanée. Puis vérifier l'état :

```bash
docker compose ps
```

Tous les services doivent être `running` (services de `docker-compose.yml` :
valeur du dépôt « services », dans `DEPOT.md`, par exemple `backend` et `db`).
Un `backend` arrêté : lire
`docker compose logs --tail 30 backend`. S'il nomme une variable
d'environnement, elle manque dans `.env` (section 5).

## 3. Mettre à jour les tables

Après chaque récupération de code, des migrations peuvent manquer. Les lister :

```bash
docker compose exec backend python manage.py showmigrations
```

Lire la sortie, pas seulement compter les `[ ]` : sur un conteneur arrêté, la
commande échoue et un comptage répondrait 0 à tort.

Une ligne `[ ]` = une migration à appliquer. **Toujours avec le compte
propriétaire** : l'application se connecte avec un compte qui ne peut pas créer
de table, et un `migrate` sans l'option échoue sur
`permission denied for schema public` (sans rien modifier).

```bash
docker compose exec backend python manage.py migrate --database owner
```

Faire de même pour chaque autre service qui a sa base (`README`). Si `migrate`
signale un rôle manquant, la base date d'avant le compte à droits limités :
procédure du `README` (`backend/database/create-app-role.sh`).

## 4. Vérifier les données fictives

**Ne pas compter depuis Django** : sans locataire choisi, la Row-Level Security
cache les lignes, et les modèles répondent 0 même quand la base est pleine.
Compter directement dans PostgreSQL, avec le compte propriétaire du conteneur :

```bash
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "<requête>"'
```

La requête qui liste les comptes fictifs (email, rôle, et leur locataire s'il
y en a plusieurs), jamais leur mot de passe, et le nom du service de la base :
valeur du dépôt « requete-des-comptes », dans `DEPOT.md`.

- **Des comptes existent** : les montrer au membre (emails fictifs, sans mot de
  passe) et passer à la suite. Ne pas relancer la commande des données de
  démonstration : elle créerait un jeu de plus.
- **Aucun compte** : proposer la commande des données de démonstration, que le
  membre lance lui-même car elle demande le mot de passe au clavier (avec uv,
  depuis le poste, si Faker, dépendance de développement, n'est pas dans l'image
  Docker) :

  ```bash
  cd backend && uv run --env-file ../.env python manage.py <commande>
  ```

  La commande des données de démonstration : valeur du dépôt
  « commande-des-donnees », dans `DEPOT.md` (`docs/architecture.md`, « Données
  fictives de démonstration »).

## 5. Variable ou secret manquant

Un secret absent fait refuser le démarrage (`CLAUDE.md`) : si le backend
s'arrête en nommant une variable vide (clé d'un service extérieur, par exemple),
suivre la procédure du `README` qui la crée ; le membre la copie lui-même dans
`.env`, puis `docker compose up -d`. Un secret ne se recopie ni dans la
conversation ni dans un fichier suivi.

## 6. Lancer l'interface

Depuis `frontend/`. Mettre à jour les dépendances quand `node_modules` manque ou
que `package-lock.json` a changé depuis la dernière installation ; en cas de
doute, la relancer, elle ne fait qu'aligner sur le fichier :

```bash
[ package-lock.json -nt node_modules/.package-lock.json ] && echo "npm ci nécessaire" || echo "dépendances à jour"
```

```bash
npm ci
```

Puis le serveur de développement, qui ne rend pas la main. Dans l'application
de bureau, Claude le lance par `preview_start` avec la configuration
`frontend` de `.claude/launch.json` (jamais par un `Bash` en arrière-plan) ;
sinon, le membre le lance dans son terminal :

```bash
npm run dev
```

Il relaie `/api` vers le backend (`APP_PORT` de `.env`). Si le port 5173
est déjà pris, une ancienne instance tourne : la réutiliser ou l'arrêter.

Ouvrir les adresses du tableau en tête de skill. **Claude ne remplit pas
l'écran de connexion** : le membre se connecte avec un email de la section 4.

## 7. La connexion échoue

| Message | Ce que c'est | Que faire |
|---|---|---|
| message générique de l'interface pour une **erreur 500** | le backend a planté, le mot de passe n'a même pas été vérifié | lire `docker compose logs --tail 40 backend` ; `relation "…" does not exist` = migrations manquantes (section 3) |
| identifiants incorrects | le mot de passe ou l'email ne correspond pas | vérifier l'email (section 4) ; le mot de passe est celui tapé lors de la création des données **sur ce poste** |
| la page ne charge pas | serveur arrêté | `docker compose ps` (section 2) ; `npm run dev` tourne-t-il ? |

Avant de rendre la main, Claude peut vérifier que la route de connexion ne
plante pas, sans aucun identifiant : un envoi vide doit répondre 400 (saisie
refusée), jamais 500.

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST -H "Content-Type: application/json" -d '{}' http://127.0.0.1:5173/<adresse>
```

L'adresse de connexion de l'API, telle que la relaie l'interface : valeur du
dépôt « adresse-de-connexion », dans `DEPOT.md`.

Mot de passe oublié : s'il n'existe pas de commande de réinitialisation dédiée,
le dire au membre et voir avec lui (administrateur dans l'application, ou nouveau
jeu fictif) ; ne pas improviser une commande qui écrit dans la base.

## 8. Tout arrêter

Pour libérer la mémoire, sans perdre les données :

1. Interface : **Ctrl+C** dans le terminal de `npm run dev`, ou `preview_stop`
   si Claude l'a lancée par `preview_start`.
2. Conteneurs : `docker compose stop`. Les données restent dans les volumes ;
   `docker compose up -d` repart de là.
3. Docker Desktop : clic droit sur la baleine, **Quit Docker Desktop**. C'est
   ce qui libère le plus : sous Windows, la machine virtuelle (`Vmmem`) garde
   plusieurs Go même conteneurs arrêtés. Si `Vmmem` reste : `wsl --shutdown`.

Jamais `docker compose down -v`.

### Vérifier que tout est arrêté

Dans le projet d'origine, après la démo, le poste restait lent alors que
l'interface était arrêtée : les conteneurs tournaient encore, et Docker gardait
plusieurs Go une fois arrêtés.

- **Conteneurs** : `docker ps` ne doit rien lister. `docker stats --no-stream`
  montre ce que chacun consomme ; un backend au repos peut prendre une part
  visible du processeur.
- **Serveurs** : rien ne doit écouter sur les ports de la démo :

  ```powershell
  Get-NetTCPConnection -State Listen -LocalPort 5173,8000 -ErrorAction SilentlyContinue
  ```

  Ports de la démo (interface, backend, autres services) : valeur du dépôt
  « ports », dans `DEPOT.md`.

- **Mémoire réelle de Docker** : le Gestionnaire des tâches affiche quelques
  centaines de Mo pour `vmmemWSL`, mais sa mémoire privée est la vraie
  occupation :

  ```powershell
  Get-Process vmmemWSL | Select-Object @{n='PrivMo';e={[int]($_.PrivateMemorySize64/1MB)}}
  ```

  Mémoire constatée sur les postes de l'équipe, pour savoir ce qui est
  normal : valeur du dépôt « memoire-constatee », dans `DEPOT.md` (dans le
  projet d'origine : 0,7 Go libre sur 7,8 avec les conteneurs lancés, 2,4 Go
  gardés par Docker une fois arrêtés).

- **Processus d'une autre conversation** : un `python`, `pytest` ou `node` lancé
  depuis `.claude/worktrees/…` ou par une autre session appartient à cette
  session. Ne jamais l'arrêter ; le signaler au membre.
- **Les tests ont besoin de Docker** : les tests du backend tournent sur
  PostgreSQL, dans le conteneur de la base (`README`). Avant `docker compose stop`
  ou de quitter Docker Desktop, demander au membre si une autre conversation
  lance des tests. Si oui, n'arrêter que la démo et garder les bases, légères :
  `docker compose stop backend`. Quitter Docker Desktop reste la décision du
  membre.

  Services de l'application à arrêter seuls (sans les bases) : valeur du
  dépôt « services-a-arreter », dans `DEPOT.md`.

- Les conversations Claude ouvertes consomment aussi (environ 1 Go pour une
  dizaine, dans le projet d'origine) : le dire au membre si la mémoire reste
  saturée.

## 9. Rendre la main

Dire au membre : les adresses ouvertes, les comptes disponibles (emails
seulement), ce qui a été mis à jour (dépendances, image, migrations), et ce qui
n'a pas été vérifié (en particulier la connexion, que Claude ne fait pas). Un
problème qui a demandé plusieurs pistes : proposer l'entrée du journal des
problèmes.
