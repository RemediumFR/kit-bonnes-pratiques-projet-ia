"""Locataire courant : le locataire dont le code lit et écrit les données.

Pendant une requête, c'est le locataire de l'utilisateur connecté (fixé par
`CurrentTenantMiddleware`, tenants/middleware.py). Hors requête (tâche de
fond, commande, test), le code le choisit explicitement :

    with tenant_context(tenant.pk):
        records = Record.objects.all()  # lignes de ce locataire seulement

Sans locataire courant, toute lecture d'une donnée métier échoue
(`NoCurrentTenantError`) au lieu de renvoyer les données de tous les
locataires : un oubli se voit tout de suite au lieu de fuiter en silence
(CLAUDE.md, « Isolation des données »).

Le locataire courant est rangé dans une `ContextVar` : une variable propre à
chaque requête, même quand plusieurs requêtes sont traitées en même temps.

Il est aussi transmis à PostgreSQL, dans un réglage de la connexion
(`TENANT_SETTING`) que lisent les règles de Row-Level Security : la base ne
montre et n'accepte alors que les lignes de ce locataire, même pour une
requête qui échapperait au filtre du code (tenants/row_security.py). Sans
locataire courant, le réglage est vide et la base ne montre aucune ligne.

Le réglage vaut pour toute la connexion : un partage de connexions entre
clients à chaque transaction (PgBouncer en mode « transaction ») demanderait
de revoir ce choix (docs/architecture.md, « Isolation entre locataires »).
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any
from uuid import UUID

from django.db import connections
from django.db.backends.base.base import BaseDatabaseWrapper
from psycopg import pq

from tenants.errors import CrossTenantError, NoCurrentTenantError
from tenants.row_security import TENANT_SETTING

_current_tenant_id: ContextVar[UUID | None] = ContextVar(
    "current_tenant_id", default=None
)


@contextmanager
def tenant_context(tenant_id: UUID) -> Iterator[None]:
    """Fait de `tenant_id` le locataire courant le temps du bloc `with`.

    Changer de locataire à l'intérieur d'un autre est refusé : dans une même
    opération, mélanger deux locataires est toujours un défaut du code.
    """
    current = _current_tenant_id.get()
    if current == tenant_id:
        # Ce locataire est déjà courant, et déjà transmis à la base : rien à
        # changer, ni en entrant, ni en sortant.
        yield
        return
    if current is not None:
        raise CrossTenantError(
            "Un locataire courant est déjà fixé : impossible d'en ouvrir un "
            "autre à l'intérieur."
        )
    token = _current_tenant_id.set(tenant_id)
    try:
        _send_to_open_connections()
        yield
    finally:
        # Rétablit l'état d'avant, même en cas d'erreur dans le bloc, dans le
        # code comme dans la base.
        _current_tenant_id.reset(token)
        _send_to_open_connections()


def get_current_tenant_id() -> UUID:
    """Renvoie le locataire courant, ou échoue s'il n'y en a pas."""
    tenant_id = _current_tenant_id.get()
    if tenant_id is None:
        raise NoCurrentTenantError(
            "Aucun locataire courant : ouvrir `tenant_context(...)` avant de "
            "lire ou d'écrire une donnée métier."
        )
    return tenant_id


# --- Transmission à PostgreSQL ---


def send_current_tenant(connection: BaseDatabaseWrapper) -> None:
    """Écrit le locataire courant (ou rien) dans le réglage de `connection`.

    Réglage valable pour toute la connexion (`false` : pas seulement la
    transaction en cours), jusqu'au prochain envoi.
    """
    tenant_id = _current_tenant_id.get()
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config(%s, %s, false)",
            [TENANT_SETTING, "" if tenant_id is None else str(tenant_id)],
        )


def _send_to_open_connections() -> None:
    """Transmet le locataire courant aux connexions déjà ouvertes.

    Une connexion pas encore ouverte le recevra à son ouverture
    (`send_current_tenant_on_connect`) : aucune connexion n'est ouverte ici.
    Une connexion restée ouverte, en revanche, reçoit le locataire : ouvrir un
    locataire parle donc à la base dès qu'une connexion existe (dans les
    tests, pytest-django la garde ouverte d'un test à l'autre : un test qui
    ouvre un locataire a accès à la base, skill `ecrire-des-tests`).
    """
    for connection in connections.all(initialized_only=True):
        raw = connection.connection
        if raw is None or raw.closed:
            continue
        if (
            connection.needs_rollback
            or raw.info.transaction_status == pq.TransactionStatus.INERROR
        ):
            # Transaction en échec : aucune requête n'y passe avant son
            # annulation. Le réglage avait alors été écrit dans cette même
            # transaction (un bloc `atomic` ouvert après le locataire se
            # referme avant lui), et son annulation le rétablit d'elle-même.
            # Cela suppose des blocs bien emboîtés : jamais de point de
            # sauvegarde manuel (`transaction.savepoint()`) annulé après la
            # sortie d'un locataire, qui ramènerait ce locataire sur la
            # connexion (docs/securite.md, « Risques connus »).
            continue
        send_current_tenant(connection)


def send_current_tenant_on_connect(
    sender: Any, connection: BaseDatabaseWrapper, **kwargs: Any
) -> None:
    """À l'ouverture d'une connexion, lui transmet le locataire courant.

    Branché sur le signal `connection_created` (tenants/apps.py). Sans
    locataire courant, rien à envoyer : le réglage d'une connexion neuve est
    vide.
    """
    if _current_tenant_id.get() is not None:
        send_current_tenant(connection)
