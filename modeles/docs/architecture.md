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
Les sections suivantes, de « Saisies refusées sans erreur 500 » à « Données
fictives de démonstration » (module backend et modules qu'elles nomment), puis de
« Client de l'API et session » à « Fenêtres, formulaires et actions » (module
interface), sont des décisions du projet d'origine, sans code fourni par le kit :
les reprendre, datées, quand le projet construit la même chose, les retirer sinon.
Les skills `ecrire-du-typescript` et `concevoir-un-ecran` en appliquent les règles
au quotidien.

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
| **Schéma exact : les écarts de Django Ninja corrigés à un seul endroit, avant l'écriture** | Dans le projet d'origine, Django Ninja déclarait « peut valoir null » tout champ facultatif ou pouvant rester vide, en texte libre un champ à choix, et facultative toute propriété qui a une valeur par défaut ; les refus communs à toute l'API n'étaient déclarés nulle part. L'interface aurait dû vérifier des cas qui n'arrivent jamais. | Une fonction corrige le schéma sans rien changer au comportement de l'API (repère de `export_openapi.py`) : « peut valoir null » seulement si la base accepte `null` ; un champ à choix déclare ses valeurs (`enum`), plus le texte vide s'il peut rester vide ; chaque propriété d'une réponse est déclarée présente, sans valeur par défaut, et aucun schéma ne sert à la fois à une saisie et à une réponse (une saisie garde ses champs facultatifs) ; 401, 403, 400 et 404 communs ajoutés aux adresses qu'ils concernent. Tests : chaque propriété comparée à son champ ; `null` et une valeur hors liste sur chaque saisie répondent 400 sur le champ ; de vraies réponses portent toutes les propriétés déclarées, aucune autre. Le schéma est produit une seule fois par processus de test (`tests/test_openapi.py`). |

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

## Saisies refusées sans erreur 500 (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine (module backend), prises en construisant son API,
puis lors de ses revues de sécurité, dont la revue complète (`offset`, caractère
nul). Règle : aucune saisie ne produit une erreur 500. Une erreur 500 sur une
saisie refusée par PostgreSQL écrit en plus la requête et ses valeurs dans son
journal (`docs/securite.md`).

| Décision | Contexte | Conséquences |
|---|---|---|
| **Toute saisie refusée répond 400, au même format, champ par champ** (`config/errors.py`) | Django Ninja répond 422, dans son format et en anglais, à une saisie de mauvais type ; l'interface doit savoir quel champ signaler. | `{"detail": "...", "errors": {"champ": ["..."]}}` ; `__all__` pour ce qui vise toute la fiche ; un refus qui ne vise aucun champ garde `{"detail": "..."}`. Messages du projet, jamais ceux de pydantic, qui peuvent reprendre la valeur saisie. |
| **Un « null » n'atteint la base que pour un champ qui peut être vide** | Django ne vérifie pas un champ facultatif laissé vide : un « null » envoyé pour un texte n'était refusé que par la base, par une erreur 500. | Pour un texte, « null » est refusé sur le champ (400) ; l'interface envoie `""` pour vider. |
| **Pagination commune, `offset` borné** (`config/pagination.py`) | Un `offset` énorme partait tel quel à PostgreSQL, qui le refusait (« bigint out of range ») par une erreur 500. | Toute liste paginée utilise la même pagination (dans le projet d'origine, `offset` jusqu'à 1 000 000). Au-delà : 400 sur « offset » (« Valeur trop grande. ») ; à la borne : 200, page vide. `maximum` sur chaque `offset` du schéma OpenAPI. Un autre service garde sa propre copie, et la borne est dans le contrat entre les deux. |
| **Caractère nul (U+0000) refusé sur son champ** | PostgreSQL refuse ce caractère dans un texte, par une erreur 500. Il n'est jamais utile dans un texte saisi. | 400 sur le champ, rien d'enregistré, pour tous les textes saisis et la recherche ; fonction commune dans `config`, que tout module peut importer. Les mots de passe ne sont pas contrôlés (seule leur empreinte va en base) ; la connexion garde sa propre réponse (celle d'un email inconnu). Ni règle dans le lecteur de Django Ninja (400 sans champ), ni rattrapage de l'erreur de PostgreSQL. |

## Écritures simultanées : verrous et contrôles communs (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine (module backend), en plus du verrouillage optimiste
(`CLAUDE.md`, champ `version`).

| Décision | Contexte | Conséquences |
|---|---|---|
| **Le parent est lu sous verrou avant d'y rattacher un enfant** | Sa revue de sécurité : sans verrou, un élément pouvait être ajouté à une fiche qu'on archivait au même instant. | Dans la transaction de l'ajout, le parent est lu par `select_for_update()` et son état vérifié (archivé : refus), comme pour une modification : un archivage lancé au même instant passe avant ou après, jamais pendant. |
| **Verrous toujours pris dans le même ordre : le parent, puis la ligne** | Le parent lu pendant la saisie ne doit pas changer avant l'écriture. | Toute saisie qui touche une fiche et une de ses parties verrouille la fiche en premier ; deux premières saisies simultanées passent l'une après l'autre, la seconde reçoit 409. |
| **`FOR NO KEY UPDATE` quand le verrou est tenu pendant un appel extérieur** (`select_for_update(no_key=True)`) | Un `FOR UPDATE` bloque aussi toute écriture d'une ligne qui pointe vers la ligne verrouillée, car PostgreSQL vérifie la clé étrangère par un `FOR KEY SHARE` : tenu pendant un appel de plusieurs secondes, il bloquerait le journal d'audit et toute création qui y est rattachée. | `no_key=True` dès que le verrou dure le temps d'un appel extérieur ; les écritures du même parent passent toujours l'une après l'autre. |
| **Contrôles communs avant une écriture, dans un module partagé** : une erreur de version commune (409), la comparaison de version, le contrôle « enregistrement archivé » | La même comparaison était recopiée dans chaque module, chacun avec son message. | Les erreurs de chaque module héritent de l'erreur commune (noms, messages, statut et schéma inchangés). Enregistrement pas encore créé (première saisie) : seule une saisie sans version passe ; une saisie sans version sur un enregistrement existant est refusée (409). Un enregistrement archivé est refusé par l'erreur propre à chaque module (400). **Seule la comparaison est commune** : chaque module garde sa lecture verrouillée (les lignes à verrouiller diffèrent) et ses messages ; l'appelant lit avec son verrou, puis appelle les contrôles dans la même transaction. |

## Réponses à choix et calculs (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine pour les questionnaires repris de son ancien
logiciel (module backend).

| Décision | Contexte | Conséquences |
|---|---|---|
| **Une colonne par réponse, en liste fermée vérifiée par la base, plutôt qu'un document JSON** | Une réponse rangée dans un JSON échappe aux règles de la base. | Chaque réponse est un code de sa liste, vérifié par une règle de la base. Seuls les codes sont enregistrés, avec la version des règles qui les a produits ; les libellés vivent dans le service, pour relire plus tard d'anciennes réponses avec les bonnes règles. Liste fermée des données recueillies : rien d'autre n'est enregistré. |
| **Totaux et scores calculés par le service, jamais saisis** | Les recalculer partout répartirait le barème. | Enregistrés par le service ; un champ envoyé en plus (total, score, résultat) est refusé (400) ; leurs bornes sont vérifiées par la base. |
| **Une seule fonction de règles, appelée par le service, la base et les données fictives** | Une règle recopiée à trois endroits finit par diverger. | Module pur, sans base ; une règle qui attend une réponse du responsable métier (`docs/points-a-valider.md`) ne change qu'à cet endroit, sans migration quand c'est possible. |
| **Chaque refus nomme le champ, jamais la valeur** (`items.0.field`) | Une valeur saisie peut être une donnée personnelle. | Aucune réponse n'est écrite dans un journal ni dans un message d'erreur. |

## Journal d'audit : lectures et refus (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine (module « données personnelles »), qui complètent
la règle de `CLAUDE.md` (toute consultation ou modification d'une donnée sensible
est tracée).

| Décision | Contexte | Conséquences |
|---|---|---|
| **La consultation est l'ouverture d'une fiche, pas son affichage dans une liste** | Une liste montre beaucoup de fiches d'un coup. | La liste n'est pas inscrite au journal ; une ligne de liste ne donne que de quoi nommer la fiche, la joindre et voir son statut ; le reste passe par l'ouverture, inscrite. |
| **Une lecture qui ne peut pas être inscrite n'a pas lieu** | Comme pour une modification : pas de consultation sans trace. | Inscription dans la même transaction que la lecture ; si elle échoue, rien n'est lu (prouvé par une panne provoquée, skill `ecrire-des-tests`). |
| **Refus d'un contrôle tracés sans le texte refusé, et limités par utilisateur** | Un contrôle qui compare une saisie à des données que l'utilisateur ne voit pas toutes (un nom parmi tous ceux de l'entreprise, par exemple) permet de les deviner une à une. | Chaque refus est inscrit au journal (auteur seulement, jamais le texte). Au-delà d'un seuil par heure (fixé dans le code), l'action est refusée à cet utilisateur (429), quel que soit le texte : la réponse ne dit plus rien. Compteurs en base, comme ceux de la connexion. |

## Appels à un service extérieur (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine pour le lien avec son second service (à garder si
le projet appelle un service extérieur ; mesures de sécurité correspondantes :
`docs/securite.md`).

| Décision | Contexte | Conséquences |
|---|---|---|
| **Client HTTP de la bibliothèque standard** | Quelques appels JSON : pas de dépendance pour si peu (`CLAUDE.md`). | Adresse et clé par variables d'environnement, sans valeur par défaut ; HTTPS exigé hors développement (refus de démarrer sinon) ; aucune redirection suivie (elle renverrait la clé au serveur désigné). |
| **Délai maximal choisi par chaque appel** | Un délai unique est trop long pour une lecture, trop court pour une action longue. | Paramètre `timeout` obligatoire de la fonction d'appel, sans valeur par défaut ; une variable d'environnement obligatoire par type d'appel (lecture ; action longue ; écran qui ne doit pas attendre), en secondes entières. Un service lent fait échouer une lecture vite, sans couper une action longue. |
| **Réponses bornées et relues** | On ne renvoie pas à l'interface une réponse non vérifiée, même de son propre service. | Réponse lue jusqu'à une taille maximale, relue contre un schéma (hors forme : 503). Toute panne (arrêt, réseau, délai, clé refusée, réponse illisible) devient un 503 au message clair ; le journal n'en garde que le type d'erreur et le code HTTP, jamais le contenu. |
| **Contrat surveillé par des exemples JSON** | Chaque côté avait sa copie des schémas : un champ renommé d'un côté laissait les deux suites de tests vertes. | Exemples de réponses et limites communes (longueurs, taille des pages, bornes), données fictives, rangés chez le service propriétaire de son API. Ce sont des données, jamais du code partagé. Le service vérifie que ses vraies réponses ont exactement les clés et les types des exemples ; l'appelant relit les exemples avec ses schémas, et ses faux services de test les servent. Les tests lisent le dossier par le chemin du dépôt : absent, ils échouent, jamais sautés. |

## Données fictives de démonstration (JJ/MM/AAAA, <étape>)

Décision du projet d'origine (module backend). Utilisée par le skill
`lancer-la-demo`.

| Décision | Contexte | Conséquences |
|---|---|---|
| **Une commande qui crée un jeu de démonstration par les vrais services** | Montrer les rôles demande plusieurs comptes et des dizaines de fiches. Le jeu de données fictif des tests ne peut pas servir : le code de l'application n'importe rien de `tests/` (règle ruff TID251). | Mêmes vérifications et même journal qu'à l'usage ; une seule transaction, rien n'est créé en cas d'erreur. Refuse de tourner hors du mode développement (`DEBUG`) et sur toute base dont l'hôte n'est pas local (liste fermée : `localhost`, `127.0.0.1`, `::1`, nom du service de la base dans Docker), pour que des comptes au mot de passe connu n'arrivent jamais sur une base distante. Faker, dépendance de développement absente de l'image Docker : lancée depuis le poste avec `uv run`. Mot de passe commun lu dans une variable d'environnement ou saisi au clavier, jamais en argument (il resterait dans l'historique du terminal), jamais affiché. Emails sur les domaines réservés aux exemples. Générateurs écrits deux fois, à dessein, pour garder les tests indépendants de la démo. |

## Client de l'API et session (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine (module interface), prises en écrivant l'appel
unique de l'interface à l'API, la connexion et l'expiration de session. Risques
correspondants : `docs/securite.md`.

| Décision | Contexte | Conséquences |
|---|---|---|
| **Un seul appel à l'API, qui ne lance jamais d'exception** (`src/api/`) | Les écrans doivent traiter chaque refus et leurs quatre états. | Résultat `{ ok, data }` ou `{ ok: false, error }` ; le genre d'erreur est une liste fermée (saisie refusée, par champ ou d'ensemble ; session ; introuvable ; conflit ; trop d'essais ; indisponible ; inattendu : 500, réseau, réponse de forme imprévue, tout autre 403), traitée par un `switch` exhaustif. L'adresse se construit depuis le gabarit généré (chemin, paramètres), avec encodage ; une adresse hors de l'API, ou un paramètre vide, `.`, `..`, ou qui contient `/` ou `\`, est refusé sans rien envoyer (le serveur redécode `%2F`). Chaque réponse est vérifiée par son schéma zod généré. Jeton anti-falsification lu à chaque requête dans le cookie, redemandé et la requête rejouée une seule fois après un refus du jeton. Aucune réponse gardée dans le cache du navigateur (`cache: "no-store"`), aucune redirection suivie (`redirect: "error"` : la saisie et le jeton partiraient avec elle). |
| **Les refus de session en un seul cas pour les écrans** | Une session peut expirer pendant l'usage : chaque écran recevrait 401, ou 403 « mot de passe à changer ». Une première version demandait à chaque écran de penser à appeler une fonction de test : un oubli passait sans bruit. | L'appel commun prévient la session, qui relit « qui suis-je » : un refus peut répondre à une requête partie avant une reconnexion, il ne suffit pas à conclure. Un écran reçoit les deux refus en un seul cas de sa liste d'erreurs (`{ kind: "session" }`), que son `switch` doit traiter : un oubli ne compile pas. Seuls les appels qui font la session (qui suis-je, connexion, déconnexion, mot de passe) reçoivent le détail : à la connexion, un 401 veut dire « mot de passe incorrect ». |
| **Chaque appel porte la personne affichée** (en-tête `X-Expected-User`) | Plusieurs onglets sur un poste partagé : un onglet resté sur une personne pouvait agir avec la session d'une autre (`docs/securite.md`). | Chaque requête porte l'identifiant de la personne que l'interface affiche, sauf « qui suis-je » et la connexion ; le backend refuse (401), avant toute action, une requête dont l'onglet attend une autre personne. À mettre en place avant le premier écran qui ouvre une fiche ou modifie des données. |
| **Session expirée : reconnexion par-dessus la page** | Revenir à l'écran de connexion démontait la page et perdait la saisie. | La page reste montée, masquée (`hidden`), sous une fenêtre de reconnexion opaque qu'Échap ne ferme pas et qui donne son titre à l'onglet. La même personne se reconnecte : page intacte. Une autre personne : la page de la précédente est démontée et l'accueil s'ouvre avant toute autre page ; la page à rouvrir est mémorisée avec son propriétaire et ne se rouvre que pour lui. |
| **Avertissement avant la fin de la session** (WCAG 2.2.1 : prévenir avant une limite de temps et permettre de la repousser) | Le backend fixe une durée d'inactivité et une durée maximale. | Quelques minutes avant la fin annoncée par le backend (5 dans le projet d'origine) : « Rester connecté » tant que la fin peut être repoussée, sinon inviter à enregistrer son travail. Temps restant relu au moment de prévenir, puis à intervalle régulier ; ces lectures automatiques sont signalées au backend et ne prolongent pas la session. À la fin, la lecture reçoit 401 et la fenêtre de reconnexion s'ouvre sans action. |

## Chargement des écrans (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine (module interface), prises avec ses deux premiers
écrans qui lisent l'API (une liste, puis une fiche).

| Décision | Contexte | Conséquences |
|---|---|---|
| **Données d'un écran chargées par l'écran, pas par le routeur** | Les quatre états (chargement, vide, erreur, normal) vivent dans l'union d'états de l'écran. | Pas de chargement déclaré dans le routeur : la page d'erreur d'une adresse reste réservée aux erreurs d'affichage. |
| **Un hook commun de chargement** (dans `src/api/`), extrait dès le deuxième écran qui charge des données | Un écran ne doit pas pouvoir oublier le retour de la session, ni une réponse dépassée. | Le hook ignore une réponse dépassée par une demande plus récente, relance sur « Réessayer », ne demande rien sous la fenêtre de reconnexion, relance une seule fois à la lecture suivante de la session après un refus de session (refusée de nouveau, la demande arrive à l'écran comme une erreur), et garde le résultat précédent pendant un rechargement (`busy`), sauf une erreur. L'écran donne une clé (ce qu'il demande) et la fonction de son module ; il peut écarter une réponse (page au-delà de la fin d'une liste). Fait de React seul, sans bibliothèque de chargement. Le nouvel essai après un refus de session est un seul état à trois cas (disponible, en attente, épuisé), dans une fonction sans React testée par Vitest : deux variables séparées pouvaient se contredire (relecture structurelle). Vérifié dans le navigateur par Playwright. |
| **Une demande en cours garde ce qui est affiché** | Remplacer une liste par « Chargement… » à chaque mot tapé la ferait clignoter. | La liste précédente reste affichée, marquée occupée (`aria-busy`) ; l'état de chargement ne s'affiche que sans rien à montrer (premier affichage, ou après une erreur). Une recherche part après une courte pause de frappe (300 ms dans le projet d'origine). |
| **Un état par élément** (`key` de l'écran) | Le hook garde le résultat précédent pendant un rechargement : d'une fiche à une autre, il aurait montré l'ancienne sous la nouvelle adresse. | Changer de fiche repart du chargement ; la réponse de la fiche quittée est ignorée. |
| **Identifiant vérifié avant l'appel** (schéma généré du paramètre) | L'API répond 404 sans corps JSON à un identifiant mal formé ; une adresse peut être saisie à la main. | Un identifiant mal formé affiche la page introuvable sans appel à l'API ; hors de portée ou inconnu (404) : la même page, sans dire si la fiche existe. La page introuvable vit dans `ui/`, pour qu'un module l'affiche sans importer le cadre. |
| **Longueur maximale lue dans les schémas générés** | Une longueur recopiée du backend finit par diverger. | Recherche et champs de texte lisent la leur dans le schéma généré au chargement de l'interface ; son absence (schéma changé) arrête le chargement avec un message. |
| **Recherche et filtre dans l'état de l'écran** | Un nom dans l'adresse de la page finirait dans l'historique et les journaux. | Jamais dans l'adresse ni dans le stockage du navigateur ; perdus au retour d'une fiche, choix laissé à l'usage dans le projet d'origine. Le texte part encore dans l'adresse de l'API : `docs/securite.md`, « Texte cherché placé dans l'adresse ». |

## Pages et rangement du code de l'interface (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine (module interface). Règles au quotidien :
`ecrire-du-typescript`, « Rangement et nommage ».

| Décision | Contexte | Conséquences |
|---|---|---|
| **Un composant d'en-tête commun à chaque page** (`ui/`) | Titre de l'onglet et h1 par page ; un lecteur d'écran doit annoncer la nouvelle page. | Le h1 peut recevoir le focus ; le cadre le lui donne après un changement d'adresse. Un écran qui charge des données garde une seule page, à la même place, dans tous ses états : un h1 recréé à l'arrivée de la réponse perdrait le focus. Introuvable : le contenu « introuvable » dans sa page. |
| **Nom dans la page, jamais dans l'onglet** | Le titre de l'onglet est conservé par l'historique du navigateur, que d'autres personnes du poste peuvent lire. | Le titre de l'onglet (et du h1 par défaut) reste générique ; seul un second titre, affiché dans le h1, peut porter un nom : la protection est le cas par défaut, et un nom dans le titre de l'onglet se voit à la relecture. Sous la fenêtre de reconnexion, l'onglet prend le titre de la fenêtre. |
| **Chaque module possède ses adresses de page** (`<module>/paths.ts`) | Des adresses recopiées divergent ; un premier essai les rangeait dans le cadre, que les modules devaient alors importer (relecture structurelle). | Constantes et fonctions qui encodent l'identifiant, jamais recopiées. Le cadre (`app/`) importe les modules, jamais l'inverse. |
| **Dépendances permises entre dossiers** | Sans règle, un élément de base finit par dépendre d'un écran. | `ui/` n'importe ni le cadre ni les modules ; `api/` peut importer la session (le chargement commun la suit), et le dossier de la session l'appel commun ; aucun des deux n'importe un module métier. Aucune règle de lint ne le vérifie dans le projet d'origine : la relecture le contrôle. |
| **Un module par sujet métier, avec ses fonctions d'appel** | Un écran appelle les fonctions de son module, jamais l'appel commun. | Dans chaque module : ses appels à l'API, typés par les types générés ; les règles de chaque écran dans des fonctions sans React, testées par Vitest ; ce qui sert à tous les écrans du sujet (nom affiché, libellés) à part. |

## Fenêtres, formulaires et actions (JJ/MM/AAAA, <étape>)

Décisions du projet d'origine (module interface), prises avec sa première
fenêtre, sa première saisie et ses premières actions sur une fiche. Règles au
quotidien : `concevoir-un-ecran`, sections 4, 6 et 7.

| Décision | Contexte | Conséquences |
|---|---|---|
| **Fenêtre commune sur une bibliothèque sans style** (`ui/`, Base UI dans le projet d'origine, installé avec sa première fenêtre) | Focus piégé, page inerte et Échap ne s'écrivent pas à la main sans risque. | Rôle d'alerte pour une confirmation, qui ne se ferme pas d'un clic à côté, seulement par un de ses boutons ou Échap ; rôle de dialogue pour une petite saisie. Habillage par les jetons ; ouverture depuis 95 % de sa taille, 150 ms, `ease-out`, fermeture sans animation ; tout s'arrête avec « réduire les animations », fondus compris. Pendant un envoi, la fenêtre ne se ferme pas et « Annuler » est désactivé. Le focus revient à l'élément qui l'avait à l'ouverture, ou au h1 s'il a disparu. |
| **Fenêtres effacées sous la reconnexion** | Constaté par Playwright : la bibliothèque rend inerte tout ce qui est hors de sa fenêtre, y compris la fenêtre de reconnexion ; la personne restait bloquée. | Une fenêtre de la page ne s'affiche pas tant que la page est recouverte par la reconnexion, puis revient telle quelle, avec la saisie faite. |
| **Liste de choix simple en `<select>` natif** | La bibliothèque propose aussi des listes déroulantes. | Le navigateur fournit une liste accessible au clavier et adaptée au mobile, sans code de plus ; la bibliothèque reste pour une liste qui a besoin de recherche ou de mise en forme. |
| **Un seul cadre de champ, des retours d'erreur communs** (`ui/`) | Chaque formulaire recopiait la liaison du libellé, de l'aide et des erreurs, et ses petites règles de retour. | Libellé, aide, note et erreurs reliés au champ (`aria-describedby`, `aria-invalid`) dans un seul cadre, partagé par les champs de texte et les listes. Après un refus : messages sous les champs ; ceux qui visent toute la fiche, et ceux d'un champ que l'écran ne montre pas, en tête ; sans message à montrer, le message général de l'API ; focus sur la première erreur. Le message d'un champ s'efface dès qu'on le modifie ; les autres restent jusqu'au prochain envoi. Fonctions sans écran, testées par Vitest. |
| **Une seule zone d'annonce par écran** (`role="status"`) | Les actions et les enregistrements en auraient eu chacun une. | Actions et enregistrements annoncent dans la même zone. Seule exception, pendant une saisie : l'annonce d'une fiche rouverte après un conflit, dans une zone du formulaire toujours présente, près des champs qu'elle explique. |
| **Saisie d'un formulaire en un seul état** | Plusieurs `useState` et leur enchaînement (envoi, report après un conflit) n'étaient vérifiés que dans le navigateur (relecture structurelle). | Le formulaire ne change son état que par des fonctions pures (début, modification, report, refus, envoi, affichage), testées par Vitest. |
| **Montant saisi : compris, réaffiché, refusé plutôt que deviné** (`ui/`, à côté de la mise en forme) | Saisie tolérante (`concevoir-un-ecran`), sans nombre à virgule flottante. | Les formes courantes sont comprises, sans conversion en nombre (espaces, symbole de la monnaie, un seul séparateur décimal) ; le montant compris s'affiche sous le champ pendant la saisie ; un montant qui mêle deux séparateurs est refusé à l'envoi, sans appel à l'API. Le signe et le nombre de chiffres restent vérifiés par l'API. |
| **Date incomplète refusée avant l'envoi** (`validity.badInput`) | Le champ de date du navigateur rend une valeur vide pour une date incomplète ou impossible : elle aurait vidé la date enregistrée. | Message sous le champ, rien ne part. |
| **Mise en forme des montants et des dates à un seul endroit** (`ui/`) | Une seule fonction, créée avec le premier écran qui montre un montant. | Le texte décimal passe à `Intl.NumberFormat` sans conversion (aucun centime perdu, testé jusqu'à 17 chiffres) ; une date du calendrier se découpe ; un instant passe par `Intl.DateTimeFormat`. Un texte d'une forme inattendue est rendu tel quel, jamais deviné. |
| **Actions : la version affichée part, la réponse s'affiche sans relecture** | Une relecture après chaque action serait une consultation de plus au journal d'audit. | Chaque action envoie la version affichée et rend la fiche à jour, affichée à la place de la lecture. Aucune action pendant un rechargement ; une lecture partie avant l'action et arrivée après est ignorée par le hook lui-même : la relecture qui suit une reconnexion garde la même clé, et l'écran ne la voit pas en cours (reproduit par Playwright avant la correction). 409 : message et « Rouvrir la fiche », le choix fait reste proposé ; 404 : page introuvable ; refus de session : la fenêtre reste ouverte, avec le choix fait. Une action réservée à un autre rôle n'est pas proposée. |
| **Enregistrement : seuls les champs changés partent** | L'API n'enregistre que les champs envoyés. | Les champs changés partent avec la version sur laquelle la saisie s'appuie ; rien de changé : aucun appel, rien au journal. La fiche rendue s'affiche sans être relue. Champs d'une fiche saisie pour quelqu'un d'autre : `autoComplete="off"`, pour que le navigateur n'y propose pas les données de la personne connectée. |
| **Saisie reportée sur la fiche rouverte après un conflit** | Sur un 409, la saisie en cours doit rester visible pendant qu'on rouvre la fiche, pour la reporter. | « Rouvrir la fiche » la relit sans fermer la saisie. Un champ que la personne n'a pas touché prend la nouvelle valeur ; un champ qu'elle a changé garde sa saisie, et s'il a aussi été changé par quelqu'un d'autre, la valeur enregistrée entre-temps s'affiche sous le champ, pour qu'elle choisisse ; le focus va au premier champ changé des deux côtés. Le second envoi part avec la nouvelle version, sans les champs non touchés. Une fiche archivée entre-temps : message, enregistrement désactivé, saisie gardée. |
| **Confirmation avant de quitter une saisie non enregistrée** (composant commun de `ui/`) | Le travail n'est jamais perdu ; aucun brouillon dans le navigateur. | Lien de l'application ou retour arrière : « Quitter sans enregistrer ? » dans la fenêtre commune (Annuler ou Échap pour rester), par le garde du routeur ; onglet fermé ou rechargé : l'alerte du navigateur (`beforeunload`). Seulement si la saisie a changé. Une navigation du cadre (session fermée, autre personne connectée) démonte d'abord la page, et le garde avec elle. Un composant plutôt qu'un hook : il porte le garde et sa fenêtre. Le garde lit sa règle dans une référence mise à jour par `useLayoutEffect`, pour qu'une page qui navigue après un enregistrement ne soit pas retenue, quelle que soit sa place dans l'arbre. |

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
