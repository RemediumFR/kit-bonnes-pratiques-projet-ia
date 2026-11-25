"""Création d'un locataire.

Avec la Row-Level Security, la base n'accepte d'écrire un locataire que lorsqu'il
est le locataire courant (tenants/row_security.py) : le locataire est donc
ouvert avant d'être créé. Seul point de création d'un locataire (commande
d'administration, tests).
"""

from collections.abc import Iterator
from contextlib import contextmanager

from django.db import transaction

from tenants.context import tenant_context
from tenants.models import Tenant


@contextmanager
def new_tenant(name: str) -> Iterator[Tenant]:
    """Crée le locataire `name` et le rend courant le temps du bloc `with`.

    Tout ce que le bloc écrit l'est dans une même transaction que le locataire :
    en cas d'erreur, rien n'est créé.

        with new_tenant("Entreprise exemple") as tenant:
            create_user(...)  # dans ce nouveau locataire
    """
    # Identifiant tiré dès la construction (valeur par défaut du modèle) :
    # il faut le connaître pour ouvrir le locataire avant de l'écrire.
    tenant = Tenant(name=name)
    # Locataire ouvert avant la transaction, refermé après elle : le locataire
    # transmis à la base est effacé une fois la transaction terminée, qu'elle
    # soit validée ou annulée (tenants/context.py).
    with tenant_context(tenant.pk), transaction.atomic():
        tenant.save()
        yield tenant
