"""Ce qu'un utilisateur voit dans son locataire : la seule règle, appelée partout.

MODÈLE À ADAPTER. Règle absolue (CLAUDE.md, « Isolation des données ») :
écrans, recherche, exports, notifications et documents passent tous par ce
service. Une ligne hors de portée est introuvable pour l'utilisateur : l'API
répond 404, jamais 403 (403 révélerait que la ligne existe).

Exemple de règle, à remplacer par celle de docs/decisions-produit.md :

| Rôle           | Lignes visibles                                    |
|----------------|----------------------------------------------------|
| Administrateur | toutes les lignes du locataire                     |
| Membre         | les lignes qui lui sont confiées                   |
| Assistant      | les lignes confiées aux membres qu'il assiste      |

La règle porte sur les personnes responsables (`visible_owners`) : elle dit
aussi pour qui un utilisateur peut créer une ligne, puisqu'on ne crée que ce
qu'on verra ensuite. Ce fichier va dans l'app des données qu'il filtre
(`<app>/services/visibility.py`).

<à adapter : modèles importés (utilisateur, rôles, rattachement des assistants,
donnée métier et son champ `owner`), rôles et règle ; un test par rôle
(tests/tenants/test_visibility.py).>
"""

from django.db.models import QuerySet

from accounts.models import AssistantAssignment, Role, User
from records.models import Record
from tenants.context import get_current_tenant_id
from tenants.errors import CrossTenantError


def visible_owners(user: User) -> QuerySet[User]:
    """Utilisateurs du locataire courant dont `user` voit les lignes.

    La règle elle-même (tableau ci-dessus). Ne dit pas si ces utilisateurs
    peuvent se voir confier des lignes (rôle, compte actif) : seulement s'ils
    sont dans la portée de `user`. Fermé par défaut : un utilisateur
    désactivé, ou un rôle inconnu, n'en voit aucun.
    """
    if user.tenant_id != get_current_tenant_id():
        raise CrossTenantError("L'utilisateur n'appartient pas au locataire courant.")
    # `User.objects` ne contient déjà que les utilisateurs du locataire courant.
    if not user.is_active:
        return User.objects.none()
    if user.role == Role.ADMIN:
        return User.objects.all()
    if user.role == Role.MEMBER:
        return User.objects.filter(pk=user.pk)
    if user.role == Role.ASSISTANT:
        assisted_ids = AssistantAssignment.objects.filter(assistant=user).values(
            "member_id"
        )
        return User.objects.filter(pk__in=assisted_ids)
    return User.objects.none()


def visible_records(user: User) -> QuerySet[Record]:
    """Renvoie les lignes que `user` peut voir, dans le locataire courant."""
    # `Record.objects` ne contient déjà que les lignes du locataire courant.
    return Record.objects.filter(owner__in=visible_owners(user))
