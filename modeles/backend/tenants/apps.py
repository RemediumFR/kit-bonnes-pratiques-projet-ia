"""Déclaration de l'app des locataires auprès de Django.

À ajouter à `INSTALLED_APPS` (« tenants ») et, pour le locataire de chaque
requête, `tenants.middleware.CurrentTenantMiddleware` à `MIDDLEWARE`.
"""

from django.apps import AppConfig
from django.db.backends.signals import connection_created

from tenants.context import send_current_tenant_on_connect


class TenantsConfig(AppConfig):
    name = "tenants"
    verbose_name = "Locataires"

    def ready(self) -> None:
        # Toute connexion ouverte pendant qu'un locataire est courant le reçoit
        # aussitôt : la Row-Level Security ne dépend pas du moment où la
        # connexion s'ouvre (tenants/context.py).
        connection_created.connect(
            send_current_tenant_on_connect,
            dispatch_uid="tenants.send_current_tenant_on_connect",
        )
