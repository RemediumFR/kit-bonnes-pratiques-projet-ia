"""Locataire courant : fixé le temps d'un bloc, jamais deux à la fois."""

import uuid

import pytest

from tenants.context import get_current_tenant_id, tenant_context
from tenants.errors import CrossTenantError, NoCurrentTenantError

# `tenant_context` transmet aussi le locataire à la connexion de la base, quand
# elle est ouverte (Row-Level Security, tenants/context.py) : ces tests ont donc
# accès à la base, comme le code qui ouvre un locataire. La transmission
# elle-même est vérifiée par tests/tenants/test_row_level_security.py.
pytestmark = pytest.mark.django_db


def test_there_is_no_current_tenant_by_default() -> None:
    with pytest.raises(NoCurrentTenantError):
        get_current_tenant_id()


def test_tenant_context_sets_the_current_tenant_then_clears_it() -> None:
    tenant_id = uuid.uuid4()

    with tenant_context(tenant_id):
        assert get_current_tenant_id() == tenant_id

    with pytest.raises(NoCurrentTenantError):
        get_current_tenant_id()


def test_tenant_context_is_cleared_even_after_an_error() -> None:
    with (
        pytest.raises(ValueError, match="erreur volontaire"),
        tenant_context(uuid.uuid4()),
    ):
        raise ValueError("erreur volontaire")

    with pytest.raises(NoCurrentTenantError):
        get_current_tenant_id()


def test_reopening_the_same_tenant_is_allowed() -> None:
    tenant_id = uuid.uuid4()

    with tenant_context(tenant_id), tenant_context(tenant_id):
        assert get_current_tenant_id() == tenant_id


def test_opening_another_tenant_inside_a_tenant_is_refused() -> None:
    with (
        tenant_context(uuid.uuid4()),
        pytest.raises(CrossTenantError),
        tenant_context(uuid.uuid4()),
    ):
        pass
