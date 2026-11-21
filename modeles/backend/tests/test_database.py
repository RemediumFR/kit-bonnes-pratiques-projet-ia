"""La base : PostgreSQL, et un compte de l'application aux droits limités.

Les tests tournent sur PostgreSQL, comme en production (CLAUDE.md), et avec le
compte de l'application, comme l'application elle-même (tests/database_roles.py).
Ce compte ne peut que lire, ajouter, modifier et supprimer des lignes
(docs/architecture.md, « Droits limités du compte de la base »).
"""

import os

import psycopg.errors
import pytest
from django.conf import settings
from django.db import DEFAULT_DB_ALIAS, ProgrammingError, connection, connections


@pytest.mark.django_db
def test_tests_run_on_postgresql() -> None:
    connection.ensure_connection()

    assert connection.vendor == "postgresql"


@pytest.mark.django_db
def test_requests_use_the_app_account_without_admin_rights() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT current_user, rolsuper, rolcreatedb, rolcreaterole,"
            " rolreplication, rolbypassrls"
            " FROM pg_roles WHERE rolname = current_user"
        )
        row = cursor.fetchone()

    assert row is not None
    current_user, *admin_rights = row
    assert current_user == settings.APP_DATABASE_USER
    assert current_user != connections["owner"].settings_dict["USER"]
    # Ni super-administrateur, ni création de base ou de compte, ni
    # réplication, ni passe-droit sur la Row-Level Security.
    assert admin_rights == [False, False, False, False, False]


@pytest.mark.django_db
def test_app_account_logs_in_with_its_own_password() -> None:
    """Le compte de l'application se connecte lui-même, avec son mot de passe.

    Les autres tests prennent son rôle depuis une connexion du propriétaire
    (tests/database_roles.py) : celui-ci vérifie la connexion directe, celle
    de l'application.
    """
    # Copie de la connexion des tests (même base), avec le compte de
    # l'application à la place du propriétaire. Le mot de passe est lu là où
    # les réglages le lisent : la connexion des tests a remplacé le sien.
    direct = connections[DEFAULT_DB_ALIAS].copy("app_login_check")
    direct.settings_dict.update(
        USER=settings.APP_DATABASE_USER,
        PASSWORD=os.environ["APP_DB_APP_PASSWORD"],
    )
    try:
        with direct.cursor() as cursor:
            cursor.execute("SELECT session_user, current_user")
            row = cursor.fetchone()
    finally:
        direct.close()

    assert row == (settings.APP_DATABASE_USER, settings.APP_DATABASE_USER)


@pytest.mark.django_db
def test_owner_may_take_the_app_role_without_inheriting_it() -> None:
    """Le propriétaire est membre du rôle de l'application, sans en hériter.

    C'est ce qui permet aux tests de prendre ce rôle (SET ROLE) sans dépendre
    du statut de super-administrateur du propriétaire (create-app-role.sh).
    """
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_option, inherit_option FROM pg_auth_members"
            " WHERE roleid = to_regrole(%s) AND member = to_regrole(%s)",
            [settings.APP_DATABASE_USER, connections["owner"].settings_dict["USER"]],
        )
        membership = cursor.fetchall()

    assert membership == [(True, False)]


@pytest.mark.django_db
def test_app_account_reads_and_writes_rows() -> None:
    # Chaque test qui crée des données le montre déjà ; celui-ci le dit à part,
    # sur une table de Django (numérotée par un compteur, une séquence).
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO django_content_type (app_label, model)"
            " VALUES ('essai', 'ligne') RETURNING id"
        )
        inserted = cursor.fetchone()
        cursor.execute(
            "UPDATE django_content_type SET model = 'autre' WHERE app_label = 'essai'"
        )
        cursor.execute("DELETE FROM django_content_type WHERE app_label = 'essai'")

    assert inserted is not None


@pytest.mark.django_db
@pytest.mark.parametrize(
    "statement",
    [
        pytest.param("CREATE TABLE intruder (id integer)", id="create-table"),
        pytest.param(
            "ALTER TABLE django_session ADD COLUMN intruder integer",
            id="alter-table",
        ),
        pytest.param("DROP TABLE django_session", id="drop-table"),
        pytest.param("TRUNCATE django_session", id="truncate-table"),
        pytest.param(
            "ALTER TABLE django_session DISABLE ROW LEVEL SECURITY",
            id="disable-row-level-security",
        ),
        pytest.param(
            "INSERT INTO django_migrations (app, name, applied)"
            " VALUES ('intruder', '0001_intruder', now())",
            id="record-migration",
        ),
        pytest.param(
            "DELETE FROM django_migrations WHERE app = 'contenttypes'",
            id="erase-migration",
        ),
        pytest.param("CREATE ROLE intruder", id="create-role"),
        pytest.param("CREATE SCHEMA intruder", id="create-schema"),
    ],
)
def test_app_account_cannot_change_structure_or_rights(statement: str) -> None:
    with pytest.raises(ProgrammingError) as error, connection.cursor() as cursor:
        cursor.execute(statement)

    # Refus pour manque de droits, et pas pour une autre raison (table
    # absente, faute de frappe) qui ferait passer le test à tort.
    assert isinstance(error.value.__cause__, psycopg.errors.InsufficientPrivilege)


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("setting", "expected"),
    [
        # Pas de ligne STATEMENT : le texte de la requête refusée.
        ("log_min_error_statement", "panic"),
        # Pas de ligne DETAIL (« Key (email)=(...) already exists »), HINT
        # ni CONTEXT : seulement le message d'erreur.
        ("log_error_verbosity", "terse"),
    ],
)
def test_refused_statements_leave_no_values_in_the_server_log(
    setting: str, expected: str
) -> None:
    """Le serveur n'écrit pas dans son journal les valeurs d'une requête refusée.

    Sinon une saisie refusée par la base (contrainte, type, valeur nulle) y
    laisserait ses valeurs, données personnelles comprises (docs/securite.md,
    « Mesures en place »). Réglages du serveur, pas de
    l'application : ce test les vérifie partout où les tests tournent (CI,
    postes avec ou sans Docker).
    """
    with connection.cursor() as cursor:
        # Nom choisi dans la liste ci-dessus, jamais une saisie : SHOW
        # n'accepte pas de paramètre.
        cursor.execute(f"SHOW {setting}")
        row = cursor.fetchone()

    assert row is not None
    assert row[0] == expected, (
        f"Régler {setting} = {expected} sur le serveur PostgreSQL : avec "
        "Docker, redémarrer la base (docker compose up -d db) ; sans "
        "Docker, l'ajouter à postgresql.conf puis recharger la configuration "
        "(README)."
    )
