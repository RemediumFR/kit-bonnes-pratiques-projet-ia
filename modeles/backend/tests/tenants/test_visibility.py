"""Ce que chacun voit dans son locataire (service unique de visibilité).

SQUELETTE À COMPLÉTER avec la règle du projet (tenants/services/visibility.py).
Un test par rôle, plus les cas fermés par défaut ; aucun ne voit jamais les
lignes d'un autre locataire.

<à adapter : rôles, attributs du jeu fictif (`member`, `assistant`,
`member_records`...) et emplacement du service.>
"""

import pytest

from accounts.models import User
from records.models import Record
from tenants.context import tenant_context
from tenants.errors import CrossTenantError
from tenants.services.visibility import visible_records
from tests.fake_tenant import FakeTenant, MakeTenant


def visible_to(fake: FakeTenant, user: User) -> set[Record]:
    """Lignes visibles par `user`, dans son locataire `fake`."""
    with tenant_context(fake.tenant.pk):
        return set(visible_records(user))


def test_admin_sees_every_record_of_the_tenant(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    make_tenant()

    assert visible_to(tenant_a, tenant_a.admin) == set(tenant_a.records)


def test_member_sees_only_own_records(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()

    assert visible_to(tenant_a, tenant_a.member) == set(tenant_a.member_records)


def test_assistant_sees_only_records_of_assisted_members(
    make_tenant: MakeTenant,
) -> None:
    tenant_a = make_tenant()

    assert visible_to(tenant_a, tenant_a.assistant) == set(tenant_a.member_records)


def test_nobody_sees_the_records_of_another_tenant(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    for user in tenant_a.users:
        assert visible_to(tenant_a, user).isdisjoint(tenant_b.records)


def test_a_user_of_another_tenant_is_refused(make_tenant: MakeTenant) -> None:
    tenant_a = make_tenant()
    tenant_b = make_tenant()

    with tenant_context(tenant_a.tenant.pk), pytest.raises(CrossTenantError):
        visible_records(tenant_b.admin)


def test_unknown_role_sees_nothing(make_tenant: MakeTenant) -> None:
    """Fermé par défaut : un rôle que le service ne connaît pas ne voit rien."""
    tenant_a = make_tenant()
    user = tenant_a.admin
    user.role = "rôle-inconnu"  # en mémoire seulement : la base le refuserait

    assert visible_to(tenant_a, user) == set()


# Un utilisateur désactivé ne voit rien : test à écrire avec l'outil qui
# désactive un compte dans le projet.
