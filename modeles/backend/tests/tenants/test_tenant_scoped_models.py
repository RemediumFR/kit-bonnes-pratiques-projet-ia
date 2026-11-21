"""Données métier : lues et écrites seulement dans le locataire courant.

MODÈLE À ADAPTER. Deux modèles servent d'exemples, tous deux héritiers de
`TenantScopedModel`, comme toute donnée métier : `User` (les utilisateurs) et
`Record`, une donnée métier confiée à un utilisateur (clé étrangère `owner`).

<à adapter : modèles importés et leurs champs obligatoires (`record_fields`) ;
attributs du jeu fictif utilisés ici (tests/fake_tenant.py) : `tenant`,
`admin`, `member`, `other_member`, `users`, `records`, `member_records`.>
"""

from typing import Any

import pytest
from django.db.models import F
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from faker import Faker

from accounts.models import Role, User
from records.models import Record
from tenants.context import tenant_context
from tenants.errors import CrossTenantError, NoCurrentTenantError
from tests.database_roles import owner_view
from tests.fake_tenant import MakeTenant


def record_fields(faker: Faker) -> dict[str, Any]:
    """Champs obligatoires d'une ligne `Record`, hors lien et locataire."""
    return {"title": faker.sentence()}


# --- Lecture ---


def test_reading_business_data_without_current_tenant_fails(
    make_tenant: MakeTenant,
) -> None:
    make_tenant()

    with pytest.raises(NoCurrentTenantError):
        list(Record.objects.all())
    with pytest.raises(NoCurrentTenantError):
        list(User.objects.all())


def test_reading_returns_only_rows_of_the_current_tenant(
    make_tenant: MakeTenant,
) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    with tenant_context(tenant_a.tenant.pk):
        assert set(Record.objects.all()) == set(tenant_a.records)
        assert set(User.objects.all()) == set(tenant_a.users)
        # Même en visant directement une ligne de l'autre locataire.
        assert not Record.objects.filter(pk=tenant_b.records[0].pk).exists()
        assert not User.objects.filter(pk=tenant_b.admin.pk).exists()


def test_django_shortcuts_only_see_the_current_tenant(make_tenant: MakeTenant) -> None:
    """Les raccourcis de Django passent par le manager par défaut, filtré."""
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    with tenant_context(tenant_a.tenant.pk):
        with pytest.raises(Http404):
            get_object_or_404(User, pk=tenant_b.admin.pk)
        with pytest.raises(Http404):
            get_object_or_404(Record, pk=tenant_b.records[0].pk)
        assert get_object_or_404(User, pk=tenant_a.admin.pk) == tenant_a.admin
    with pytest.raises(NoCurrentTenantError):
        get_object_or_404(User, pk=tenant_a.admin.pk)


def test_without_the_code_filter_the_database_shows_only_the_current_tenant(
    make_tenant: MakeTenant,
) -> None:
    """Seconde barrière : même sans le filtre du code, rien d'un autre locataire.

    `_base_manager` est le manager de Django sans notre filtre. Avec la
    Row-Level Security, la base ne lui montre que le locataire courant, et
    rien sans locataire courant.
    """
    tenant_a = make_tenant()
    make_tenant()

    assert not Record._base_manager.exists()
    with tenant_context(tenant_a.tenant.pk):
        assert set(Record._base_manager.all()) == set(tenant_a.records)


# --- Écriture ligne par ligne ---


def test_new_row_takes_the_current_tenant(
    make_tenant: MakeTenant, faker: Faker
) -> None:
    tenant_a = make_tenant()

    with tenant_context(tenant_a.tenant.pk):
        record = Record.objects.create(owner=tenant_a.member, **record_fields(faker))

    assert record.tenant_id == tenant_a.tenant.pk


def test_new_row_without_current_tenant_is_refused(
    make_tenant: MakeTenant, faker: Faker
) -> None:
    tenant_a = make_tenant()

    with pytest.raises(NoCurrentTenantError):
        Record(owner=tenant_a.member, **record_fields(faker)).save()


def test_saving_a_row_of_another_tenant_is_refused(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    record_of_b = make_tenant().records[0]

    with tenant_context(tenant_a.tenant.pk), pytest.raises(CrossTenantError):
        record_of_b.save()


def test_new_row_linked_to_another_tenant_is_refused(
    make_tenant: MakeTenant, faker: Faker
) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    with tenant_context(tenant_a.tenant.pk):
        # Lien donné par l'objet (déjà chargé)...
        with pytest.raises(CrossTenantError):
            Record.objects.create(owner=tenant_b.member, **record_fields(faker))
        # ... ou seulement par son identifiant.
        with pytest.raises(CrossTenantError):
            Record(owner_id=tenant_b.member.pk, **record_fields(faker)).save()
        assert set(Record.objects.all()) == set(tenant_a.records)
    with tenant_context(tenant_b.tenant.pk):
        assert set(Record.objects.all()) == set(tenant_b.records)


def test_link_to_an_object_built_in_memory_is_checked_in_the_database(
    make_tenant: MakeTenant, faker: Faker
) -> None:
    """Un objet construit à la main ne dit pas de quel locataire il vient."""
    tenant_a = make_tenant()
    tenant_b = make_tenant()
    pretended_owner = User(pk=tenant_b.member.pk, tenant_id=tenant_a.tenant.pk)

    with tenant_context(tenant_a.tenant.pk), pytest.raises(CrossTenantError):
        Record(owner=pretended_owner, **record_fields(faker)).save()


def test_link_check_does_not_rely_on_the_database_hiding_rows(
    make_tenant: MakeTenant, faker: Faker
) -> None:
    """Le lien vers un autre locataire est refusé même par un compte qui voit tout.

    Avec le compte de l'application, la Row-Level Security cache déjà les
    lignes des autres locataires. Le compte propriétaire, lui (maintenance),
    les voit toutes : la vérification du code doit refuser d'elle-même. Rien
    n'est écrit : le lien est refusé avant l'écriture.
    """
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    with (
        owner_view(),
        tenant_context(tenant_a.tenant.pk),
        pytest.raises(CrossTenantError),
    ):
        # Identifiant seul : le locataire de la ligne liée est cherché en base.
        Record(owner_id=tenant_b.member.pk, **record_fields(faker)).save()


def test_changing_a_link_to_another_tenant_is_refused(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()
    record = tenant_a.member_records[0]

    with tenant_context(tenant_a.tenant.pk):
        record.owner_id = tenant_b.member.pk
        with pytest.raises(CrossTenantError):
            record.save(update_fields=["owner"])
        record.refresh_from_db()

    assert record.owner_id == tenant_a.member.pk


def test_a_row_that_knows_its_tenant_is_not_written_without_current_tenant(
    make_tenant: MakeTenant, faker: Faker
) -> None:
    """Même une ligne qui indique son locataire ne s'écrit pas sans locataire courant.

    Une tâche qui oublierait d'ouvrir son locataire échoue au lieu d'écrire.
    """
    fake = make_tenant()
    with tenant_context(fake.tenant.pk):
        user = User.objects.get(pk=fake.member.pk)
    user.last_login = timezone.now()

    with pytest.raises(NoCurrentTenantError):
        user.save(update_fields=["last_login"])
    with pytest.raises(NoCurrentTenantError):
        Record(
            tenant_id=fake.tenant.pk, owner_id=fake.member.pk, **record_fields(faker)
        ).save()
    with tenant_context(fake.tenant.pk):
        user.save(update_fields=["last_login"])


# --- Écritures groupées (qui ne passent pas par save) ---


def test_update_cannot_move_rows_to_another_tenant(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    with tenant_context(tenant_a.tenant.pk):
        with pytest.raises(CrossTenantError):
            Record.objects.update(tenant=tenant_b.tenant)
        with pytest.raises(CrossTenantError):
            Record.objects.update(tenant_id=tenant_b.tenant.pk)
        assert set(Record.objects.all()) == set(tenant_a.records)


def test_update_cannot_link_rows_to_another_tenant(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    with tenant_context(tenant_a.tenant.pk):
        with pytest.raises(CrossTenantError):
            Record.objects.update(owner=tenant_b.member)
        with pytest.raises(CrossTenantError):
            Record.objects.update(owner_id=tenant_b.member.pk)
        # Valeur calculée par la base : impossible à vérifier, donc refusée.
        with pytest.raises(CrossTenantError):
            Record.objects.update(owner=F("owner"))
        assert not Record.objects.filter(owner=tenant_b.member).exists()


def test_update_only_touches_the_current_tenant(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()
    owners_of_b = {record.owner_id for record in tenant_b.records}

    with tenant_context(tenant_a.tenant.pk):
        updated = Record.objects.update(owner=tenant_a.other_member)

    assert updated == len(tenant_a.records)
    with tenant_context(tenant_b.tenant.pk):
        assert set(Record.objects.values_list("owner_id", flat=True)) == owners_of_b


def test_bulk_create_takes_the_current_tenant_and_checks_links(
    make_tenant: MakeTenant, faker: Faker
) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    with tenant_context(tenant_a.tenant.pk):
        [created] = Record.objects.bulk_create(
            [Record(owner=tenant_a.member, **record_fields(faker))]
        )
        with pytest.raises(CrossTenantError):
            Record.objects.bulk_create(
                [Record(owner=tenant_b.member, **record_fields(faker))]
            )

    assert created.tenant_id == tenant_a.tenant.pk


def test_bulk_create_cannot_overwrite_a_row_of_another_tenant(
    make_tenant: MakeTenant,
) -> None:
    """Un « upsert » modifierait la ligne en conflit, quel que soit son locataire."""
    tenant_a = make_tenant()
    tenant_b = make_tenant()
    target = tenant_b.member

    with tenant_context(tenant_a.tenant.pk), pytest.raises(CrossTenantError):
        User.objects.bulk_create(
            [User(email=target.email, role=Role.ADMIN)],
            update_conflicts=True,
            unique_fields=["email"],
            update_fields=["role", "password"],
        )

    with tenant_context(tenant_b.tenant.pk):
        target_after = User.objects.get(pk=target.pk)
    assert (target_after.role, target_after.password) == (target.role, target.password)


def test_bulk_update_changes_links_within_the_tenant(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    record = tenant_a.member_records[0]

    with tenant_context(tenant_a.tenant.pk):
        record.owner = tenant_a.other_member
        updated = Record.objects.bulk_update([record], ["owner"])
        record.refresh_from_db()

    assert updated == 1
    assert record.owner_id == tenant_a.other_member.pk


def test_bulk_update_cannot_change_tenant_or_link_elsewhere(
    make_tenant: MakeTenant,
) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()
    record = tenant_a.member_records[0]

    with tenant_context(tenant_a.tenant.pk):
        with pytest.raises(CrossTenantError):
            Record.objects.bulk_update([record], ["tenant"])
        record.owner = tenant_b.member
        with pytest.raises(CrossTenantError):
            Record.objects.bulk_update([record], ["owner"])
        record.refresh_from_db()

    assert record.owner_id == tenant_a.member.pk
