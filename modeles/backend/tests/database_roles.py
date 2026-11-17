"""Rôle PostgreSQL des tests : celui du compte de l'application.

Les tests se connectent à la base de test avec le compte propriétaire, qui l'a
créée, puis chaque connexion prend aussitôt le rôle du compte de l'application
(`SET ROLE`, tests/conftest.py). PostgreSQL applique alors les droits, et la
Row-Level Security s'il y en a, de ce compte, exactement comme pour l'application,
qui, elle, se connecte directement avec son compte limité.

Pourquoi pas une connexion directe avec le compte de l'application : avec la
Row-Level Security, un test ne pourrait plus vérifier l'état de toute la base
(« aucune ligne créée »), puisqu'il ne verrait que les lignes permises ; une telle
vérification passerait à tort. `owner_view` rend au test, le temps d'une lecture
et sur la même connexion (donc en voyant ses données, pas encore enregistrées), le
regard du propriétaire : toute la base.

Réglages lus (config/env.py, exemple de `config/settings.py`) :
`settings.APP_DATABASE_USER`, et les deux alias de base `default` et `owner`.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from django.conf import settings
from django.db import DEFAULT_DB_ALIAS, connections
from django.db.backends.base.base import BaseDatabaseWrapper
from psycopg import sql


def take_app_role(connection: BaseDatabaseWrapper) -> None:
    """Fait agir `connection` avec les droits du compte de l'application."""
    with connection.cursor() as cursor:
        cursor.execute(
            sql.SQL("SET ROLE {}").format(sql.Identifier(settings.APP_DATABASE_USER))
        )


def take_app_role_on_connect(
    sender: Any, connection: BaseDatabaseWrapper, **kwargs: Any
) -> None:
    """Branché sur `connection_created` pendant les tests (tests/conftest.py)."""
    if connection.alias == DEFAULT_DB_ALIAS:
        take_app_role(connection)


@contextmanager
def owner_view() -> Iterator[None]:
    """Le temps du bloc, lit la base comme son propriétaire : toute la base.

    Réservé aux vérifications qui portent sur toute la base. Jamais pour
    préparer les données d'un test : elles doivent l'être avec les droits de
    l'application. Avec plusieurs locataires, les managers filtrés exigent
    toujours un locataire courant : lire avec `Modèle._base_manager`.
    """
    connection = connections[DEFAULT_DB_ALIAS]
    with connection.cursor() as cursor:
        cursor.execute("RESET ROLE")
    try:
        yield
    finally:
        take_app_role(connection)
