"""Row-Level Security : la base ne montre et n'accepte que le locataire courant.

Seconde barrière de l'isolation entre locataires (tenants/row_security.py).
Ces tests écrivent du SQL brut, qui échappe au filtre du code : seule la base
protège alors les données des autres locataires.

MODÈLE À ADAPTER. La liste des tables se construit d'elle-même ; seuls les
exemples ci-dessous nomment des tables du projet.

<à adapter : tables attendues dans `test_the_list_of_tenant_tables_is_complete` ;
tables où l'on ne fait qu'ajouter des lignes (`APPEND_ONLY_TABLES`, par exemple
le journal d'audit) ; table, colonnes et attributs du jeu fictif des deux tests
d'écriture en SQL brut (`records_record`, `owner_id`, `member`, `records`).>
"""

from uuid import UUID

import psycopg.errors
import pytest
from django.apps import apps
from django.contrib.auth.models import AnonymousUser
from django.db import (
    DEFAULT_DB_ALIAS,
    ProgrammingError,
    connection,
    connections,
    transaction,
)
from django.db.backends.base.base import BaseDatabaseWrapper
from django.http import HttpRequest, HttpResponse
from django.test import RequestFactory
from psycopg import sql

from tenants.context import tenant_context
from tenants.middleware import CurrentTenantMiddleware
from tenants.models import TenantScopedModel
from tenants.row_security import POLICY_NAME, TENANT_SETTING
from tests.database_roles import owner_view
from tests.fake_tenant import FakeTenant, MakeTenant

# Chaque table de données métier, avec la colonne qui désigne son locataire :
# toutes les tables des modèles qui héritent de TenantScopedModel, plus celle
# des locataires. Une nouvelle table de données métier s'ajoute ainsi d'elle-même.
TENANT_TABLES: list[tuple[str, str]] = [("tenants_tenant", "id")] + sorted(
    (model._meta.db_table, "tenant_id")
    for model in apps.get_models()
    if issubclass(model, TenantScopedModel)
)
TABLE_IDS = [table for table, _ in TENANT_TABLES]

# Tables où le compte de l'application ne peut qu'ajouter et lire des lignes.
APPEND_ONLY_TABLES: frozenset[str] = frozenset()


def count_rows(
    table: str, tenant_column: str = "", tenant_id: UUID | None = None
) -> int:
    """Nombre de lignes de `table` que la base laisse voir (SQL brut).

    Avec `tenant_column` et `tenant_id` : seulement les lignes de ce locataire.
    """
    query = sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table))
    params = None
    if tenant_column:
        query += sql.SQL(" WHERE {} = %s").format(sql.Identifier(tenant_column))
        params = [tenant_id]
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        row = cursor.fetchone()
    assert row is not None
    count: int = row[0]
    return count


def tenant_setting(on: BaseDatabaseWrapper | None = None) -> str:
    """Locataire que la base a reçu (texte vide si aucun)."""
    target = connection if on is None else on
    with target.cursor() as cursor:
        cursor.execute("SELECT current_setting(%s, true)", [TENANT_SETTING])
        row = cursor.fetchone()
    return (row[0] if row else None) or ""


@pytest.fixture
def two_tenants(make_tenant: MakeTenant) -> tuple[FakeTenant, FakeTenant]:
    return make_tenant(), make_tenant()


# --- Chaque table de données métier a sa règle ---


def test_the_list_of_tenant_tables_is_complete() -> None:
    """Garde-fou du garde-fou : la liste n'est pas vide par erreur."""
    assert {"tenants_tenant", "accounts_user", "records_record"} <= set(TABLE_IDS)
    assert set(TABLE_IDS) >= APPEND_ONLY_TABLES


@pytest.mark.django_db
@pytest.mark.parametrize("table", TABLE_IDS)
def test_every_tenant_table_has_its_row_security(table: str) -> None:
    """Une table de données métier sans sa règle fait échouer ce test.

    Correction : ajouter `tenant_row_security(...)` à la migration qui crée la
    table (tenants/row_security.py).
    """
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT relrowsecurity FROM pg_class WHERE oid = %s::regclass", [table]
        )
        enabled = cursor.fetchone()
        cursor.execute(
            "SELECT count(*) FROM pg_policies WHERE tablename = %s AND policyname = %s",
            [table, POLICY_NAME],
        )
        policies = cursor.fetchone()

    assert enabled == (True,)
    assert policies == (1,)


# --- Lecture ---


@pytest.mark.django_db
@pytest.mark.parametrize("table", TABLE_IDS)
def test_without_current_tenant_the_database_shows_no_row(
    two_tenants: tuple[FakeTenant, FakeTenant], table: str
) -> None:
    assert count_rows(table) == 0
    # Les lignes existent bien : sinon, le test passerait sans rien prouver.
    with owner_view():
        assert count_rows(table) > 0


@pytest.mark.django_db
@pytest.mark.parametrize(("table", "tenant_column"), TENANT_TABLES, ids=TABLE_IDS)
def test_with_a_current_tenant_the_database_shows_only_its_rows(
    two_tenants: tuple[FakeTenant, FakeTenant], table: str, tenant_column: str
) -> None:
    tenant_a, tenant_b = two_tenants

    with tenant_context(tenant_a.tenant.pk):
        assert count_rows(table, tenant_column, tenant_b.tenant.pk) == 0
        assert count_rows(table, tenant_column, tenant_a.tenant.pk) > 0


# --- Modification, suppression, écriture ---


def rows_changed_or_refused(statement: sql.Composed, params: list[UUID]) -> int | str:
    """Nombre de lignes touchées par `statement`, ou « refusé » si le compte
    de l'application n'a pas le droit de l'exécuter sur cette table."""
    try:
        # Bloc atomic : un refus n'empêche pas la requête suivante du test.
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(statement, params)
            changed: int = cursor.rowcount
            return changed
    except ProgrammingError as error:
        if isinstance(error.__cause__, psycopg.errors.InsufficientPrivilege):
            return "refusé"
        raise


@pytest.mark.django_db
@pytest.mark.parametrize(("table", "tenant_column"), TENANT_TABLES, ids=TABLE_IDS)
def test_rows_of_another_tenant_can_be_neither_modified_nor_deleted(
    two_tenants: tuple[FakeTenant, FakeTenant], table: str, tenant_column: str
) -> None:
    tenant_a, tenant_b = two_tenants
    with owner_view():
        rows_of_b = count_rows(table, tenant_column, tenant_b.tenant.pk)
    column = sql.Identifier(tenant_column)
    target = sql.Identifier(table)

    with tenant_context(tenant_a.tenant.pk):
        outcomes = [
            rows_changed_or_refused(
                sql.SQL("UPDATE {t} SET {c} = {c} WHERE {c} = %s").format(
                    t=target, c=column
                ),
                [tenant_b.tenant.pk],
            ),
            rows_changed_or_refused(
                sql.SQL("DELETE FROM {t} WHERE {c} = %s").format(t=target, c=column),
                [tenant_b.tenant.pk],
            ),
        ]

    # Sur une table où l'on ne fait qu'ajouter des lignes, modifier et
    # supprimer sont refusés d'office, quel que soit le locataire ; ailleurs, la
    # Row-Level Security cache les lignes de l'autre locataire : aucune touchée.
    expected = "refusé" if table in APPEND_ONLY_TABLES else 0
    assert outcomes == [expected, expected]
    with owner_view():
        assert count_rows(table, tenant_column, tenant_b.tenant.pk) == rows_of_b


def assert_refused_by_row_security(statement: str, params: list[UUID]) -> None:
    """La base refuse `statement` au nom de la Row-Level Security."""
    with pytest.raises(ProgrammingError) as error, connection.cursor() as cursor:
        cursor.execute(statement, params)
    assert isinstance(error.value.__cause__, psycopg.errors.InsufficientPrivilege)
    assert "row-level security" in str(error.value)


@pytest.mark.django_db
def test_a_row_for_another_tenant_cannot_be_written(
    two_tenants: tuple[FakeTenant, FakeTenant],
) -> None:
    tenant_a, tenant_b = two_tenants

    with tenant_context(tenant_a.tenant.pk):
        assert_refused_by_row_security(
            "INSERT INTO records_record (id, tenant_id, owner_id, created_at,"
            " updated_at) VALUES (gen_random_uuid(), %s, %s, now(), now())",
            [tenant_b.tenant.pk, tenant_b.member.pk],
        )


@pytest.mark.django_db
def test_a_row_cannot_be_moved_to_another_tenant(
    two_tenants: tuple[FakeTenant, FakeTenant],
) -> None:
    tenant_a, tenant_b = two_tenants

    with tenant_context(tenant_a.tenant.pk):
        assert_refused_by_row_security(
            "UPDATE records_record SET tenant_id = %s WHERE id = %s",
            [tenant_b.tenant.pk, tenant_a.records[0].pk],
        )


@pytest.mark.django_db
def test_a_tenant_cannot_be_created_outside_its_own_context(
    two_tenants: tuple[FakeTenant, FakeTenant],
) -> None:
    tenant_a, _ = two_tenants

    with tenant_context(tenant_a.tenant.pk):
        assert_refused_by_row_security(
            "INSERT INTO tenants_tenant (id, name, created_at)"
            " VALUES (gen_random_uuid(), 'Locataire fictif', now())",
            [],
        )


# --- Le locataire courant transmis à la base ---


@pytest.mark.django_db
def test_the_current_tenant_is_sent_to_the_database_then_erased() -> None:
    tenant_id = UUID("00000000-0000-4000-8000-000000000001")

    assert tenant_setting() == ""
    with tenant_context(tenant_id):
        assert tenant_setting() == str(tenant_id)
        with tenant_context(tenant_id):
            pass
        # Un locataire rouvert à l'intérieur (le même) ne l'efface pas en sortant.
        assert tenant_setting() == str(tenant_id)
    assert tenant_setting() == ""


@pytest.mark.django_db
def test_the_current_tenant_is_erased_even_after_an_error() -> None:
    tenant_id = UUID("00000000-0000-4000-8000-000000000002")

    with pytest.raises(RuntimeError), tenant_context(tenant_id):
        raise RuntimeError("erreur dans le bloc")

    assert tenant_setting() == ""


@pytest.mark.django_db
def test_a_connection_opened_inside_a_tenant_context_receives_the_tenant() -> None:
    """Une connexion ouverte en cours de route reçoit aussi le locataire."""
    tenant_id = UUID("00000000-0000-4000-8000-000000000003")
    new_connection = connections.create_connection(DEFAULT_DB_ALIAS)
    try:
        with tenant_context(tenant_id):
            received = tenant_setting(on=new_connection)
    finally:
        new_connection.close()

    assert received == str(tenant_id)


@pytest.mark.django_db
def test_a_request_runs_in_the_user_tenant_then_the_connection_keeps_none(
    make_tenant: MakeTenant,
) -> None:
    """Le middleware ouvre le locataire de l'utilisateur, puis l'efface : la
    connexion, réutilisée par la requête suivante, ne garde aucun locataire."""
    fake = make_tenant()
    seen_during_request: list[str] = []

    def view(request: HttpRequest) -> HttpResponse:
        seen_during_request.append(tenant_setting())
        return HttpResponse()

    request = RequestFactory().get("/")
    request.user = fake.member
    CurrentTenantMiddleware(view)(request)

    assert seen_during_request == [str(fake.tenant.pk)]
    assert tenant_setting() == ""


@pytest.mark.django_db
def test_an_anonymous_request_has_no_current_tenant() -> None:
    seen_during_request: list[str] = []

    def view(request: HttpRequest) -> HttpResponse:
        seen_during_request.append(tenant_setting())
        return HttpResponse()

    request = RequestFactory().get("/")
    request.user = AnonymousUser()
    CurrentTenantMiddleware(view)(request)

    assert seen_during_request == [""]
