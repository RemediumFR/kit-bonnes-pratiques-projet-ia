# Architecture

Architecture, stack, principes de données et décisions de mise en œuvre. Complète
`docs/plan-et-decisions.md` ; les règles de code sont dans `CLAUDE.md`.

À lire avant de toucher à la structure ou aux données. À mettre à jour à chaque
décision de structure, de stack, de données ou de mise en œuvre, au format ci-dessous
(contexte, décision, conséquences, date).

Dernière mise à jour : JJ/MM/AAAA.

## Vue d'ensemble

<à adapter : les parties de l'application, ce que chacune détient, comment elles
communiquent (par API uniquement), où elles sont installées.>

## Rester réversible vers un SaaS

Un passage ultérieur au SaaS (tout hébergé chez nous) doit rester possible sans
réécriture. Règles appliquées dès le départ :

1. Tout tourne en conteneurs Docker.
2. Toute la configuration passe par variables d'environnement, préfixées par partie
   de l'application ; chaque conteneur ne reçoit que les siennes.
3. Chaque table métier porte un identifiant de locataire (`tenant_id`), même si une
   installation n'en sert qu'un. <à adapter : à retirer si le projet n'a jamais
   qu'un locataire.>
4. Les parties ne communiquent que par API ; réseaux Docker séparés entre parties
   qui ne doivent pas se joindre.
5. Un export complet des données d'un client est disponible.

## Stack technique (inscrite dans `CLAUDE.md`)

| Couche | Choix |
|---|---|
| Backend | Python 3.12, Django (version LTS) + Django Ninja |
| Dépendances Python | uv, versions figées dans `uv.lock` |
| Base de données | PostgreSQL 17 ; Row-Level Security si plusieurs locataires |
| Frontend | React + TypeScript + Tailwind (Vite) |
| Tâches de fond | File de tâches sur PostgreSQL (Procrastinate) |
| Supervision | Sentry, ou équivalent auto-hébergé |

## Décisions de mise en œuvre

Une section par sujet, ajoutée à la suite, avec dans son titre la date et l'étape
où la décision a été prise : `## <Sujet> (JJ/MM/AAAA, <étape>)`. Une ligne dit dans
quelle PR, puis un tableau :

| Décision | Contexte | Conséquences |
|---|---|---|
| <à adapter : la décision, en gras> | <pourquoi il fallait décider, options écartées> | <ce que cela implique, où c'est appliqué, ce qui reste à faire> |

Une décision revue plus tard ne s'efface pas : sa ligne dit ce qui l'a remplacée, et
la nouvelle décision va dans une nouvelle section datée. Exemples de sujets :
« Isolation des données », « Connexion et sessions », « Journal d'audit », « Socle de
l'interface », « Schéma OpenAPI ». Les trois sections qui suivent accompagnent les
fichiers des modules du kit (backend ; backend et interface ; plusieurs entreprises
clientes) : les dater et les garder si le projet les installe, les retirer sinon.

## Droits limités du compte de la base (JJ/MM/AAAA, mise en place)

Prises en installant le module backend du kit. Mesure correspondante :
`docs/securite.md`.

| Décision | Contexte | Conséquences |
|---|---|---|
| **Deux comptes PostgreSQL : le propriétaire des tables et l'application** | Avec le compte super-administrateur créé par Docker, une injection SQL ou une erreur de code pourrait supprimer une table, et la Row-Level Security ne s'applique jamais à ce compte. | Le propriétaire (`APP_DB_USER`) crée les tables et ne sert qu'aux migrations : `python manage.py migrate --database owner`. Toutes les requêtes de l'application passent par `default`, le compte de l'application (`APP_DB_APP_USER`) : lire, ajouter, modifier, supprimer des lignes, rien d'autre. Un `migrate` lancé sans `--database owner` échoue. Les deux noms doivent différer, sinon l'application refuse de démarrer (`backend/config/env.py`, exemple de réglages). |
| **Compte créé par un script, droits donnés par une migration** | Créer un compte demande des droits d'administration, que les migrations n'auront pas forcément au déploiement. Les droits sur les tables, eux, doivent suivre chaque nouvelle table, sur les postes, en CI et dans la base de test. | `backend/database/create-app-role.sh` crée le compte (relançable) : lancé par PostgreSQL au premier démarrage d'une base Docker vide, par la CI, ou à la main. Une migration écrite à la main (modèle : `backend/database/migrations/app_account_privileges.py`) donne les droits sur les tables existantes et à venir, et retire l'écriture dans la liste des migrations appliquées. |
| **Tests lancés avec les droits du compte de l'application** | Des tests lancés avec le propriétaire ne verraient pas un droit manquant, ni la Row-Level Security. | `backend/tests/conftest.py` : la base de test est créée, migrée et supprimée par le propriétaire ; chaque connexion des tests prend le rôle du compte de l'application (`tests/database_roles.py`). `tests/test_database.py` vérifie le compte et ses refus. |
| **Journal du serveur sans les valeurs des requêtes refusées** | Une saisie refusée par la base (contrainte, type, valeur nulle) laisserait ses valeurs dans le journal de PostgreSQL, données personnelles comprises. | `log_min_error_statement=panic` et `log_error_verbosity=terse` : dans `docker-compose.yml` pour les postes, par une étape de `ci-backend.yml` en CI, à la main pour une base hors Docker. Vérifié par `tests/test_database.py`. |
| **Mot de passe du propriétaire encore transmis au conteneur de l'application** | Permet de lancer les migrations depuis ce conteneur. | `RACCOURCI (avant pilote)` : au déploiement, une tâche de migration à part sera seule à recevoir ce mot de passe, et le propriétaire ne sera pas super-administrateur. |

## Schéma OpenAPI (JJ/MM/AAAA, démarrage de l'interface)

Prises en reliant le backend et l'interface (modules backend et interface du kit).

| Décision | Contexte | Conséquences |
|---|---|---|
| **Schéma écrit dans un fichier committé, jamais servi** | L'interface tire ses types de l'API ; servir le schéma décrirait l'API à qui le demande. | `python manage.py export_openapi --output ../frontend/openapi.json` ; `npm run api:generate` en tire les types et les schémas de vérification (`frontend/openapi-ts.config.ts`). Les deux fichiers sont committés. |
| **Vérifié « à jour » des deux côtés** | Un schéma oublié laisserait l'interface typée contre une API qui n'existe plus. | `ci-backend.yml` compare le schéma à celui que produit l'API ; `ci-frontend.yml` régénère les types et refuse toute différence. |

## Isolation entre locataires (JJ/MM/AAAA, mise en place)

Prises en installant le module « plusieurs entreprises clientes » du kit
(`backend/tenants/`). Deux barrières : le code, puis la base ; la règle de
`CLAUDE.md` veut que la base ne soit jamais la seule. Risques connus :
`docs/securite.md`.

| Décision | Contexte | Conséquences |
|---|---|---|
| **Un locataire courant, et un accès filtré qui échoue sans lui** (`tenants/context.py`, `tenants/models.py`) | Passer le locataire à la main dans chaque requête a été écarté : un seul oubli suffirait. | Le middleware fixe le locataire de l'utilisateur connecté ; hors requête, `tenant_context(...)`. Toute donnée métier hérite de `TenantScopedModel` : son manager par défaut ne voit que le locataire courant, et échoue sans lui au lieu de tout renvoyer. Deux locataires emboîtés sont refusés. |
| **Les écritures aussi sont vérifiées** | Les clés étrangères de la base sont vérifiées sans la Row-Level Security : un lien vers une ligne d'un autre locataire passerait. | `save()`, `update()`, `bulk_create()` et `bulk_update()` refusent une ligne d'un autre locataire, un changement de locataire et un lien vers une ligne absente du locataire courant (même message qu'elle existe ailleurs ou non) ; une valeur calculée par la base (`F()`) dans un lien est refusée ; `bulk_create(update_conflicts=True)` aussi, car il modifierait une ligne d'un autre locataire. |
| **Une règle de Row-Level Security par table de données métier** (`tenants/row_security.py`) | Le filtre du code peut être oublié, ou contourné par du SQL écrit à la main. | La règle ne laisse lire, modifier, supprimer ou écrire que les lignes du locataire courant ; sans locataire courant, aucune. Posée dans la migration qui crée la table (`tenant_row_security(...)`) ; un test échoue si une table l'oublie (`tests/tenants/test_row_level_security.py`). Pas de `FORCE` : le propriétaire, qui lance les migrations, n'y est pas soumis. |
| **Locataire transmis par un réglage de la connexion** (`app.current_tenant_id`) | La base ne connaît pas le locataire courant du code. | Écrit à l'entrée de `tenant_context`, effacé à la sortie, même en cas d'erreur ; une connexion ouverte en cours de route le reçoit à son ouverture. Le nom du réglage ne change jamais (écrit dans les règles des bases existantes). **Contraintes** : pas de point de sauvegarde manuel annulé après la sortie d'un locataire ; pas de partage de connexions par transaction (PgBouncer en mode « transaction ») sans revoir ce choix. Coût : deux petits allers-retours avec la base par requête. |
| **La connexion demande le locataire à la base** | Avec la Row-Level Security, la connexion ne voit aucun utilisateur avant de connaître son locataire. | Une fonction de la base renvoie seulement le locataire d'un email (ou d'un identifiant) ; le code ouvre ensuite ce locataire et lit l'utilisateur. Elle s'exécute avec les droits du propriétaire (`SECURITY DEFINER`) : chemin de recherche figé, droit d'exécution réservé au compte de l'application, tests dédiés. Le kit ne la fournit pas : elle dépend du modèle des utilisateurs. |
| **Aucun accès du code ne lit tous les locataires** | Un manager « sans filtre » serait le premier oubli venu. | Une opération qui porte réellement sur tous les locataires (maintenance) passe par le compte propriétaire, comme les migrations. |
| **Un seul point de création d'un locataire** (`tenants/services/tenants.py`, `new_tenant`) | La base n'accepte d'écrire un locataire que lorsqu'il est le locataire courant. | `new_tenant` ouvre le locataire, puis l'écrit dans une transaction avec ce que le bloc crée ; commande d'administration et tests l'utilisent. |
| **Dans un locataire, un seul service décide qui voit quoi** (`services/visibility.py`) | Une règle de visibilité recopiée écran par écran finit par diverger. | Écrans, recherche, exports, notifications et documents l'appellent ; fermé par défaut (rôle inconnu, compte désactivé : rien) ; hors de portée, 404. |

## Principes de données

- Transactions : toute écriture en plusieurs étapes dans `transaction.atomic()`.
- Verrouillage optimiste (champ `version`) sur les fiches modifiables à plusieurs.
- Journal d'audit de toute consultation ou modification d'une donnée sensible : on
  ne fait qu'y ajouter des lignes, dans la même transaction que l'action, sans
  donnée personnelle.
- Identifiants aléatoires (UUID) plutôt que des numéros qui se suivent.
- Deux comptes de base : le propriétaire, pour les migrations ; l'application, aux
  droits limités aux lignes.
- Sauvegardes : <à adapter : fréquence, conservation, site distinct, test de
  restauration régulier.>
