#!/usr/bin/env bash
# Crée, ou remet en ordre, le compte PostgreSQL de l'application, aux droits
# limités (docs/architecture.md, « Droits limités du compte de la base »).
#
# Deux comptes accèdent à la base :
#   - le compte propriétaire (APP_DB_USER) crée et modifie les tables ; il ne
#     sert qu'aux migrations (`python manage.py migrate --database owner`) ;
#   - le compte de l'application (APP_DB_APP_USER) fait toutes les requêtes de
#     l'application. Ce script lui permet seulement de se connecter ; une
#     migration lui donne ensuite le droit de lire, ajouter, modifier et
#     supprimer des lignes, rien de plus (modèle :
#     database/migrations/app_account_privileges.py).
#
# Lancé :
#   - par PostgreSQL, au premier démarrage d'une base Docker vide (dossier
#     monté sur /docker-entrypoint-initdb.d, voir docker-compose.yml) ;
#   - par la CI, contre sa base jetable (ci-backend.yml) ;
#   - à la main, sur une base déjà créée :
#       docker compose exec db bash /docker-entrypoint-initdb.d/create-app-role.sh
#
# Peut être relancé sans risque : le compte est créé s'il manque, puis ses
# attributs et son mot de passe sont fixés à nouveau (un mot de passe changé
# dans .env est ainsi reporté dans la base).
#
# Variables lues :
#   - POSTGRES_USER, POSTGRES_DB : compte propriétaire et base (fournies par
#     l'image postgres, ou par la CI) ;
#   - APP_DB_APP_USER, APP_DB_APP_PASSWORD : le compte à créer.
# Connexion : socket local du conteneur, ou variables standard de PostgreSQL
# (PGHOST, PGPASSWORD...) quand elles sont fixées (CI).
#
# <à adapter : préfixe APP_ des variables, le même que dans .env.example.>

# Le corps est une fonction exécutée dans un sous-shell (parenthèses) : quand
# PostgreSQL « source » ce script au lieu de l'exécuter, ses options (set) et
# son éventuel `exit` ne touchent pas le script de démarrage de PostgreSQL.
create_app_role() (
    set -euo pipefail

    : "${POSTGRES_USER:?POSTGRES_USER manquant}"
    : "${POSTGRES_DB:?POSTGRES_DB manquant}"
    : "${APP_DB_APP_USER:?APP_DB_APP_USER manquant (voir .env.example)}"
    : "${APP_DB_APP_PASSWORD:?APP_DB_APP_PASSWORD manquant (voir .env.example)}"

    # Le même nom retirerait au propriétaire ses droits (ALTER ROLE plus bas).
    if [ "$APP_DB_APP_USER" = "$POSTGRES_USER" ]; then
        echo "APP_DB_APP_USER doit être différent de APP_DB_USER." >&2
        exit 1
    fi

    # Les valeurs passent par des variables psql, insérées entre guillemets
    # par psql lui-même (:"nom" pour un nom, :'valeur' pour un texte) : un nom
    # ou un mot de passe ne peut pas modifier la requête. Rien n'est affiché,
    # pas même le mot de passe.
    # Le mot de passe n'est pas passé sur la ligne de commande de psql, que
    # tout compte de la machine peut lire (liste des processus) : psql le lit
    # lui-même dans la variable d'environnement (\getenv, psql 15 et plus),
    # visible seulement du compte qui lance le script.
    psql --no-psqlrc --quiet -v ON_ERROR_STOP=1 \
        --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
        -v app_user="$APP_DB_APP_USER" \
        -v owner_user="$POSTGRES_USER" \
        -v db_name="$POSTGRES_DB" <<'EOSQL'
\getenv app_password APP_DB_APP_PASSWORD


-- Crée le compte s'il n'existe pas encore (CREATE ROLE ne connaît pas
-- « IF NOT EXISTS ») : la requête produit l'ordre, \gexec l'exécute.
SELECT format('CREATE ROLE %I', :'app_user')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'app_user')
\gexec

-- Attributs fixés un à un, même ceux qui valent déjà ainsi par défaut : ni
-- super-administrateur, ni création de base ou de compte, ni réplication, ni
-- droits hérités d'un autre compte, et aucun passe-droit sur la Row-Level
-- Security (NOBYPASSRLS).
ALTER ROLE :"app_user" WITH
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOINHERIT
    NOREPLICATION
    NOBYPASSRLS
    PASSWORD :'app_password';

-- Droit de se connecter à la base, donné explicitement pour ne pas dépendre
-- des droits que PostgreSQL accorde par défaut à tous les comptes (se
-- connecter à n'importe quelle base, y créer des tables temporaires). Ces
-- droits par défaut ne donnent aucun accès à nos tables : seule la migration
-- des droits en donne.
GRANT CONNECT ON DATABASE :"db_name" TO :"app_user";

-- Le propriétaire peut prendre le rôle de l'application (SET ROLE), sans hériter
-- de ses droits (il en a déjà davantage) : c'est ainsi que les tests agissent
-- avec les droits de l'application (backend/tests/database_roles.py). Sans
-- cette appartenance, seul un super-administrateur pourrait le faire, et les
-- tests échoueraient le jour où le propriétaire ne l'est plus.
GRANT :"app_user" TO :"owner_user" WITH INHERIT FALSE, SET TRUE;
EOSQL
)

create_app_role
