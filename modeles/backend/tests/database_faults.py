"""Pannes provoquées dans la base de test : le seul outil permis.

Règles (skill ecrire-des-tests, « Provoquer une panne ») : une panne se provoque
seulement dans la transaction d'un test ordinaire, que PostgreSQL annule à la fin
du test, et seulement parmi une liste fermée de pannes. Les tests agissent avec le
compte propriétaire, souvent super-administrateur sur les postes et en CI : sans
ces garde-fous, un test pourrait toucher toute la base de développement, ou faire
des changements qui ne s'annulent pas.

Pannes disponibles :

- `revoke_from_app_account` : le compte de l'application perd un droit sur une
  table (écriture refusée, comme un disque plein ou une attaque).

Les autres pannes de la liste du skill (délai maximal d'une requête, ligne
bloquée par une seconde connexion) s'ajoutent ici, avec leur test
(tests/test_database_faults.py), le jour où un test en a besoin.

Une panne n'est jamais levée en cours de test : la lever annulerait aussi ce
que le test a fait pendant la panne, et il ne prouverait plus rien. Elle dure
jusqu'à la fin du test, quand PostgreSQL annule la transaction.

Le code de l'application n'importe jamais rien de tests/ (ruff, règle TID251).
"""

from typing import Literal, get_args

from django.conf import settings
from django.db import DEFAULT_DB_ALIAS, connections
from psycopg import sql

from tests.database_roles import owner_view

TablePrivilege = Literal["SELECT", "INSERT", "UPDATE", "DELETE"]


class UnsafeFaultError(RuntimeError):
    """La panne demandée pourrait déborder du test : refusée."""


def _check_safe_to_break() -> None:
    """Refuse d'agir hors de la base de test ou hors de la transaction d'un test.

    La transaction d'un test ordinaire est ouverte par Django, qui la marque
    (`_from_testcase`, attribut interne de Django 5.2) et l'annule à la fin du
    test. Un test `transaction=True` n'en a pas : ses changements sont
    réellement enregistrés, même dans un bloc `atomic` qu'il ouvrirait
    lui-même. Si Django changeait cette marque, l'outil refuserait toute panne :
    les tests échoueraient, rien ne déborderait.
    """
    connection = connections[DEFAULT_DB_ALIAS]
    name = str(connection.settings_dict["NAME"])
    if not name.startswith("test_"):
        raise UnsafeFaultError(
            f"Panne refusée : la base « {name} » n'est pas une base de test."
        )
    outermost = connection.atomic_blocks[0] if connection.atomic_blocks else None
    if not getattr(outermost, "_from_testcase", False):
        raise UnsafeFaultError(
            "Panne refusée : seulement dans la transaction d'un test ordinaire, "
            "annulée à la fin du test (jamais dans un test transaction=True)."
        )


def revoke_from_app_account(privilege: TablePrivilege, table: str) -> None:
    """Retire au compte de l'application le droit `privilege` sur `table`.

    Jusqu'à la fin du test. Exemple : le journal d'audit ne peut plus être
    écrit, `revoke_from_app_account("INSERT", "audit_auditevent")`.
    """
    _check_safe_to_break()
    # Vérifiés avant d'être insérés dans l'ordre SQL (le droit l'est tel quel).
    if privilege not in get_args(TablePrivilege):
        raise UnsafeFaultError(f"Droit inattendu : {privilege!r}")
    connection = connections[DEFAULT_DB_ALIAS]
    if table not in connection.introspection.table_names():
        raise UnsafeFaultError(f"Table inconnue de la base de test : {table!r}")
    # Le propriétaire des tables est seul à pouvoir retirer ce droit.
    with owner_view(), connection.cursor() as cursor:
        cursor.execute(
            sql.SQL("REVOKE {privilege} ON {table} FROM {role}").format(
                privilege=sql.SQL(privilege),
                table=sql.Identifier(table),
                role=sql.Identifier(settings.APP_DATABASE_USER),
            )
        )
