"""Locataire de chaque requête : celui de l'utilisateur connecté.

À placer dans `MIDDLEWARE` après `AuthenticationMiddleware` (qui identifie
l'utilisateur), et après les middlewares qui peuvent déconnecter la personne
(durée maximale de la session...).
"""

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from tenants.context import tenant_context


class CurrentTenantMiddleware:
    """Fixe le locataire courant : celui de l'utilisateur connecté.

    Toute la requête se déroule alors dans ce locataire (`tenants.context`).
    Sans utilisateur connecté, il n'y a pas de locataire courant : une lecture
    de donnée métier échouerait. À la sortie, la connexion à la base ne garde
    aucun locataire pour la requête suivante.

    Suppose que le modèle des utilisateurs hérite de `TenantScopedModel` (il
    porte alors un `tenant_id`).
    """

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        user = request.user
        tenant_id = getattr(user, "tenant_id", None)
        if user.is_authenticated and tenant_id is not None:
            with tenant_context(tenant_id):
                return self.get_response(request)
        return self.get_response(request)
