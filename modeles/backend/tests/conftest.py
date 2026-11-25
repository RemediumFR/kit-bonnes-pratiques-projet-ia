"""Réglages et fixtures communs à tous les tests du backend.

Fixture principale : `make_tenant`, qui crée un jeu de données fictif complet en
une ligne. L'outil lui-même et ses types sont dans tests/fake_tenant.py.

Les tests tournent avec les droits du compte de l'application, comme
l'application elle-même : la base de test est créée, migrée puis supprimée par
le compte propriétaire, et chaque connexion des tests prend aussitôt le rôle
du compte de l'application (tests/database_roles.py).
"""

from collections.abc import Iterator
from pathlib import Path
from random import Random

import pytest
from django.db import DEFAULT_DB_ALIAS, connections
from django.db.backends.signals import connection_created
from faker import Faker
from faker.providers.date_time import Provider as DateTimeProvider
from pytest_django import Settings

from tests.database_names import folder_test_database_name
from tests.database_roles import take_app_role_on_connect
from tests.fake_tenant import FakeTenant, MakeTenant, build_fake_tenant

_APP_ROLE_SIGNAL = "tests.take_app_role_on_connect"


@pytest.fixture(scope="session")
def django_db_modify_db_settings(django_db_modify_db_settings: None) -> None:
    """Fait créer et migrer la base de test par le compte propriétaire.

    Remplace la fixture de pytest-django du même nom, après l'avoir lancée
    (paramètre du même nom). Le compte de l'application ne peut ni créer de
    base ni créer de table : c'est le propriétaire qui le fait, comme
    `migrate --database owner` hors des tests.
    """
    connection = connections[DEFAULT_DB_ALIAS]
    owner = connections["owner"].settings_dict
    connection.close()
    connection.settings_dict["USER"] = owner["USER"]
    connection.settings_dict["PASSWORD"] = owner["PASSWORD"]
    # Une base de test par dossier (tests/database_names.py). Même nom pour
    # les deux comptes : ils désignent la même base, que Django ne crée
    # qu'une fois ; deux noms différents en créeraient deux.
    name = folder_test_database_name(
        owner["NAME"], Path(__file__).resolve().parent.parent
    )
    for alias in (DEFAULT_DB_ALIAS, "owner"):
        connections[alias].settings_dict.setdefault("TEST", {})["NAME"] = name


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup: None) -> Iterator[None]:
    """Donne aux tests les droits du compte de l'application, une fois la base prête.

    Remplace la fixture de pytest-django du même nom, après l'avoir lancée
    (paramètre du même nom) : la base de test existe alors, migrée. Chaque
    connexion ouverte ensuite prend le rôle du compte de l'application (SET
    ROLE) : mêmes droits, même Row-Level Security que l'application. La
    connexion reste celle du propriétaire, ce qui permet aux vérifications de
    voir toute la base le temps d'une lecture (`owner_view`).
    """
    connection_created.connect(take_app_role_on_connect, dispatch_uid=_APP_ROLE_SIGNAL)
    connections[DEFAULT_DB_ALIAS].close()
    yield
    # Après les tests, pytest-django supprime la base de test : avec le seul
    # compte propriétaire, sans le rôle de l'application.
    connection_created.disconnect(dispatch_uid=_APP_ROLE_SIGNAL)
    connections[DEFAULT_DB_ALIAS].close()


@pytest.fixture(autouse=True)
def same_security_profile_everywhere(settings: Settings) -> None:
    """Même profil de sécurité pour les tests, sur le poste comme en CI.

    Les réglages de sécurité sont calculés au démarrage à partir de APP_DEBUG,
    qui vaut « true » sur un poste et « false » en CI : sans cette fixture, un
    test pourrait passer à un endroit et échouer à l'autre.

    Les tests suivent le profil de production (cookies protégés), sauf la
    redirection HTTPS : le client de test de Django parle HTTP. Cette
    redirection est vérifiée en CI par `check --deploy`.
    """
    settings.SECURE_SSL_REDIRECT = False
    settings.SESSION_COOKIE_SECURE = True
    settings.CSRF_COOKIE_SECURE = True


@pytest.fixture(scope="session", autouse=True)
def faker_session_locale() -> list[str]:
    """Langue des données fictives de la fixture `faker` (fournie par Faker),
    pour tous les tests.

    Réglage prévu par Faker pour toute la session. `autouse` est
    indispensable : Faker ne lit cette langue que si la fixture fait partie de
    celles du test. Sans lui, il produit des données américaines ; un test le
    vérifie (tests/test_fake_tenant.py).

    <à adapter : langue des données fictives, par exemple fr_FR.>
    """
    return ["fr_FR"]


def _rand_seconds_as_on_linux(
    self: DateTimeProvider, start_datetime: int, end_datetime: int
) -> float:
    """Tirage des secondes d'une date fictive tel que Faker le fait sous Linux
    (faker/providers/date_time/__init__.py, `_rand_seconds`), refus d'un
    intervalle vide compris."""
    if start_datetime > end_datetime:
        raise ValueError(
            "empty range for _rand_seconds: start datetime must be before than "
            "end datetime"
        )
    # Le générateur de Faker n'est pas typé : on nomme le type de son tirage.
    draws: Random = self.generator.random
    return draws.uniform(start_datetime, end_datetime)


@pytest.fixture(scope="session", autouse=True)
def same_fake_data_everywhere() -> Iterator[None]:
    """Mêmes données fictives sur le poste (Windows) qu'en CI (Linux).

    Faker tire les secondes d'une date avec `random.randint` sous Windows et
    `random.uniform` ailleurs : les deux ne consomment pas le même nombre de
    tirages, si bien qu'à graine égale toutes les valeurs suivantes (noms,
    emails...) diffèrent. Dans le projet d'origine, un test de recherche
    passait sur le poste et échouait en CI. La fixture impose partout le tirage
    de Linux, celui de la CI.

    `_rand_seconds` est une méthode privée de Faker : si une version la
    renomme, `setattr` échoue et tous les tests le signalent ;
    tests/test_fake_tenant.py vérifie qu'une même graine donne la même date
    qu'en CI.
    """
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(DateTimeProvider, "_rand_seconds", _rand_seconds_as_on_linux)
        yield


@pytest.fixture
def make_tenant(db: None, faker: Faker) -> MakeTenant:
    """Crée un jeu de données fictif complet en une ligne : `tenant = make_tenant()`.

    Données générées avec Faker, à partir d'une graine fixe : un même test
    produit toujours les mêmes données, ce qui facilite la reproduction d'un
    échec. Appeler la fixture plusieurs fois dans un test crée plusieurs jeux
    distincts.
    """

    def _make_tenant() -> FakeTenant:
        return build_fake_tenant(faker)

    return _make_tenant
