"""L'outil de pannes provoquées : il agit, et refuse ce qui pourrait déborder.

Règles : skill ecrire-des-tests, « Provoquer une panne ».
"""

import threading
from collections.abc import Callable

import psycopg.errors
import pytest
from django.db import ProgrammingError, connection, connections, transaction
from pytest import MonkeyPatch

from tests.database_faults import UnsafeFaultError, revoke_from_app_account


def read_content_types() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM django_content_type")


@pytest.mark.django_db
def test_a_revoked_privilege_is_refused_until_the_end_of_the_test() -> None:
    read_content_types()

    revoke_from_app_account("SELECT", "django_content_type")

    with pytest.raises(ProgrammingError) as error, transaction.atomic():
        read_content_types()
    assert isinstance(error.value.__cause__, psycopg.errors.InsufficientPrivilege)


@pytest.mark.django_db
def test_the_fault_does_not_outlive_its_test() -> None:
    """Lancé après le précédent (même fichier) : la panne a été annulée."""
    read_content_types()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("privilege", "table"),
    [
        ("TRUNCATE", "django_content_type"),
        ("SELECT; DROP TABLE django_session", "django_content_type"),
        ("SELECT", "table_inexistante"),
    ],
)
def test_only_a_known_privilege_on_a_known_table_can_be_revoked(
    privilege: str, table: str
) -> None:
    with pytest.raises(UnsafeFaultError):
        revoke_from_app_account(privilege, table)  # type: ignore[arg-type]  # valeur hors liste, exprès


def refusal_in_another_thread(action: Callable[[], None]) -> UnsafeFaultError | None:
    """Lance `action` dans un autre fil d'exécution ; renvoie le refus de l'outil.

    Un autre fil a sa propre connexion à la base, hors de la transaction du
    test, comme une tâche de fond : ce qu'il écrit est réellement enregistré.
    (Un test `transaction=True` serait l'autre cas, mais il est aujourd'hui
    impossible : skill ecrire-des-tests, « Provoquer une panne ».)

    None si l'outil n'a pas refusé : l'action a réussi, ou elle a échoué
    autrement (erreur affichée par pytest).
    """
    refusals: list[UnsafeFaultError] = []

    def run() -> None:
        try:
            action()
        except UnsafeFaultError as refusal:
            refusals.append(refusal)
        finally:
            connections.close_all()

    thread = threading.Thread(target=run)
    thread.start()
    thread.join()
    return refusals[0] if refusals else None


def revoke_in_own_transaction() -> None:
    with transaction.atomic():
        revoke_from_app_account("SELECT", "django_content_type")


@pytest.mark.django_db
@pytest.mark.parametrize(
    "action",
    [
        pytest.param(
            lambda: revoke_from_app_account("SELECT", "django_content_type"),
            id="sans-transaction",
        ),
        pytest.param(revoke_in_own_transaction, id="dans-son-propre-bloc-atomic"),
    ],
)
def test_no_fault_outside_the_transaction_of_an_ordinary_test(
    action: Callable[[], None],
) -> None:
    """Hors de la transaction du test, une panne serait réellement enregistrée,
    même dans un bloc atomic ouvert par le code : refusée."""
    refusal = refusal_in_another_thread(action)

    assert isinstance(refusal, UnsafeFaultError)
    read_content_types()


@pytest.mark.django_db
def test_no_fault_outside_the_test_database(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setitem(connection.settings_dict, "NAME", "base_de_developpement")

    with pytest.raises(UnsafeFaultError):
        revoke_from_app_account("SELECT", "django_content_type")
