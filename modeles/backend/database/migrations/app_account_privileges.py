"""MODÈLE DE MIGRATION : droits du compte de l'application sur les tables.

À copier comme migration de la première app qui crée des tables, juste après sa
migration initiale (par exemple `<app>/migrations/0002_app_account_privileges.py`),
puis à compléter : nom de l'app dans `dependencies`, et à supprimer d'ici. Tant
qu'il est ici, Django ne le charge pas (il est hors de toute app) et PostgreSQL
l'ignore au démarrage (il ne lance que les `.sh` et `.sql` du dossier monté, pas
ses sous-dossiers). Rangé dans un dossier `migrations/` pour que ruff le traite
déjà comme une migration (`ruff.toml`, RUF012). Il complète
`database/create-app-role.sh`, qui crée le compte sans lui donner aucun droit sur
les tables (docs/architecture.md, « Droits limités du compte de la base »).

Les tables appartiennent au compte propriétaire, qui lance les migrations
(`migrate --database owner`). Le compte de l'application, nommé par
APP_DB_APP_USER (`settings.APP_DATABASE_USER`, voir config/env.py), reçoit ici le
droit de lire, ajouter, modifier et supprimer des lignes, et rien d'autre : ni
créer, modifier ou supprimer une table, ni vider une table d'un coup (TRUNCATE),
ni désactiver une protection de la base.

Écrite à la main, pas générée par Django : Django ne gère pas les droits.
"""

from django.conf import settings
from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor
from django.db.migrations.state import StateApps
from psycopg import sql

# {role} est remplacé par le nom du compte, mis entre guillemets par psycopg
# (sql.Identifier) : un nom inattendu ne peut pas modifier l'ordre SQL.
GRANT_STATEMENTS = (
    # Tables et compteurs (séquences) déjà créés...
    "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}",
    "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}",
    # ... et ceux que créeront les migrations suivantes, lancées par le même
    # compte propriétaire.
    (
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {role}"
    ),
    (
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        "GRANT USAGE, SELECT ON SEQUENCES TO {role}"
    ),
    # La liste des migrations appliquées reste lisible (Django la consulte),
    # mais seul le propriétaire l'écrit : l'application ne peut pas faire
    # croire qu'une migration a été appliquée, ou ne l'a pas été.
    "REVOKE INSERT, UPDATE, DELETE ON django_migrations FROM {role}",
)

# Retour arrière : le compte de l'application ne garde aucun droit sur les
# tables. Il peut toujours se connecter (create-app-role.sh).
REVOKE_STATEMENTS = (
    "ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON SEQUENCES FROM {role}",
    "ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM {role}",
    "REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {role}",
    "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {role}",
)


def _run_for_app_account(
    schema_editor: BaseDatabaseSchemaEditor, statements: tuple[str, ...]
) -> None:
    """Exécute chaque ordre pour le compte de l'application."""
    role = sql.Identifier(settings.APP_DATABASE_USER)
    with schema_editor.connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(sql.SQL(statement).format(role=role))


def grant_app_account_privileges(
    apps: StateApps, schema_editor: BaseDatabaseSchemaEditor
) -> None:
    _run_for_app_account(schema_editor, GRANT_STATEMENTS)


def revoke_app_account_privileges(
    apps: StateApps, schema_editor: BaseDatabaseSchemaEditor
) -> None:
    _run_for_app_account(schema_editor, REVOKE_STATEMENTS)


class Migration(migrations.Migration):
    dependencies = [
        # <à adapter : ("nom_de_l_app", "0001_initial").>
    ]

    operations = [
        migrations.RunPython(
            grant_app_account_privileges, revoke_app_account_privileges
        ),
    ]
