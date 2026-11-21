"""Locataire, et modèle de base de toute donnée métier.

Règle (CLAUDE.md, « Isolation des données ») : tout modèle contenant des
données métier hérite de `TenantScopedModel`, qui lui donne :

- un identifiant aléatoire (UUID) plutôt qu'un numéro 1, 2, 3 : on ne devine
  pas les identifiants des autres, et les données d'un locataire pourront être
  regroupées avec d'autres (passage d'une installation par client à une
  installation partagée) sans collision de numéros ;
- un `tenant_id`, le locataire propriétaire de la ligne ;
- un manager `objects` toujours filtré sur le locataire courant
  (`tenants.context`), qui échoue s'il n'y a pas de locataire courant ;
- des écritures vérifiées : comme une lecture, une écriture échoue sans
  locataire courant ; une ligne ne s'enregistre que dans le locataire courant,
  et ne peut pas pointer vers une ligne d'un autre locataire.

La Row-Level Security de PostgreSQL ajoute une seconde barrière : la base ne
montre et n'accepte que les lignes du locataire courant
(tenants/row_security.py). Aucun accès du code ne lit donc tous les
locataires. La connexion, qui doit trouver un utilisateur avant de connaître
son locataire, demande ce locataire à la base (docs/architecture.md,
« Isolation entre locataires »). Une opération qui porte réellement sur tous
les locataires (maintenance) passe par le compte propriétaire, comme les
migrations.

Migrations de cette app : `makemigrations tenants` crée la table des
locataires ; la migration suivante lui pose sa règle de Row-Level Security
(`tenant_row_security("tenants_tenant", tenant_column="id")`).
"""

import uuid
from collections.abc import Collection, Iterable, Iterator
from typing import Any, TypeVar, cast

from django.db import models
from django.db.models.expressions import Combinable

from tenants.context import get_current_tenant_id
from tenants.errors import CrossTenantError


class Tenant(models.Model):
    """Entreprise cliente de l'installation : l'unité d'isolation des données."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("nom", max_length=200)
    created_at = models.DateTimeField("créé le", auto_now_add=True)

    class Meta:
        verbose_name = "locataire"
        verbose_name_plural = "locataires"

    def __str__(self) -> str:
        # Pas le nom : une entreprise porte souvent le nom de son fondateur, et
        # cette représentation peut finir dans un journal ou un message
        # d'erreur (CLAUDE.md : aucune donnée personnelle dans les journaux).
        return f"Locataire {self.pk}"


# --- Vérifications communes aux écritures ---
#
# La base ne peut pas interdire seule un lien entre deux locataires (il
# faudrait des clés étrangères composées, que Django ne sait pas déclarer) :
# chaque écriture le vérifie ici. Coût : au plus une requête par clé étrangère
# dont la ligne liée n'est pas déjà chargée.

_TENANT_FIELDS = frozenset({"tenant", "tenant_id"})


def _tenant_scoped_foreign_keys(
    model: type[models.Model],
) -> Iterator[models.ForeignKey[Any, Any]]:
    """Clés étrangères de `model` qui pointent vers une donnée métier."""
    for field in model._meta.concrete_fields:
        if not isinstance(field, models.ForeignKey):
            continue
        related_model = field.related_model
        if isinstance(related_model, type) and issubclass(
            related_model, TenantScopedModel
        ):
            yield field


def _linked_row_is_in_tenant(
    field: models.ForeignKey[Any, Any], value: object, tenant_id: uuid.UUID
) -> bool:
    """La ligne désignée par `value` (objet ou identifiant) existe-t-elle dans
    le locataire `tenant_id` ?

    Une seule question, qui a le même sens quel que soit le compte de la base :
    une ligne inexistante et une ligne d'un autre locataire donnent toutes deux
    « non ».
    """
    if isinstance(value, TenantScopedModel) and not value._state.adding:
        # Ligne lue en base : son locataire est connu sans requête.
        return value.tenant_id == tenant_id
    if isinstance(value, models.Model):
        # Objet construit en mémoire (`User(pk=...)`) : son locataire n'est pas
        # sûr, il est cherché en base d'après son identifiant.
        value = value.pk
    if isinstance(value, Combinable):
        # Valeur calculée par la base (F(), sous-requête...) : impossible à
        # vérifier avant l'écriture.
        raise CrossTenantError(
            f"Le lien « {field.name} » doit être une ligne ou son identifiant, "
            "pas une valeur calculée : passer par save()."
        )
    related_model = field.related_model
    if not isinstance(related_model, type):  # exclu par _tenant_scoped_foreign_keys
        raise TypeError(f"Lien « {field.name} » : modèle lié non résolu.")
    # `_base_manager` : le manager de Django, sans le filtre du code ; le
    # locataire est donné explicitement.
    return related_model._base_manager.filter(pk=value, tenant_id=tenant_id).exists()


def _check_link(
    field: models.ForeignKey[Any, Any], value: object, tenant_id: uuid.UUID
) -> None:
    """Refuse un lien vers une ligne qui n'est pas dans le locataire `tenant_id`.

    Une ligne inexistante est refusée aussi : la base vérifie ses clés
    étrangères sans appliquer la Row-Level Security, et ne refuserait donc pas
    un lien vers une ligne d'un autre locataire. Même message dans les deux
    cas : il ne dit pas si la ligne existe ailleurs.
    """
    if value is not None and not _linked_row_is_in_tenant(field, value, tenant_id):
        raise CrossTenantError(
            f"Écriture refusée : le champ « {field.name} » désigne une ligne "
            "absente du locataire courant."
        )


# Borné à `models.Model` plutôt qu'à `TenantScopedModel`, défini plus bas :
# cette référence en avant a fait planter mypy (erreur interne, mypy 1.19.1 et
# son extension Django). `_check_before_write` rétablit le type exact.
_M = TypeVar("_M", bound=models.Model)


def _check_before_write(
    obj: models.Model, update_fields: Iterable[str] | None = None
) -> None:
    """Applique `TenantScopedModel.check_tenant_before_write` à `obj`."""
    if not isinstance(obj, TenantScopedModel):
        raise TypeError("Réservé aux modèles qui héritent de TenantScopedModel.")
    obj.check_tenant_before_write(update_fields=update_fields)


class TenantScopedQuerySet(models.QuerySet[_M]):
    """Requêtes sur une donnée métier : les écritures groupées sont vérifiées.

    `update()`, `bulk_create()` et `bulk_update()` ne passent pas par `save()` :
    elles refont ici les vérifications de `TenantScopedModel`.
    """

    def update(self, **kwargs: Any) -> int:
        if _TENANT_FIELDS & kwargs.keys():
            raise CrossTenantError("Le locataire d'une ligne ne change jamais.")
        tenant_id = get_current_tenant_id()
        for field in _tenant_scoped_foreign_keys(self.model):
            for key in (field.name, field.attname):
                if key in kwargs:
                    _check_link(field, kwargs[key], tenant_id)
        return super().update(**kwargs)

    def bulk_create(
        self,
        objs: Iterable[_M],
        batch_size: int | None = None,
        ignore_conflicts: bool = False,
        update_conflicts: bool = False,
        update_fields: Collection[str] | None = None,
        unique_fields: Collection[str] | None = None,
    ) -> list[_M]:
        if update_conflicts:
            # En cas de conflit (même email, même identifiant...), PostgreSQL
            # modifierait la ligne existante, quel que soit son locataire.
            raise CrossTenantError(
                "bulk_create(update_conflicts=True) refusé : il pourrait modifier "
                "une ligne d'un autre locataire. Passer par update_or_create()."
            )
        objs = list(objs)
        for obj in objs:
            _check_before_write(obj)
        return super().bulk_create(
            objs,
            batch_size=batch_size,
            ignore_conflicts=ignore_conflicts,
            update_fields=update_fields,
            unique_fields=unique_fields,
        )

    def bulk_update(
        self, objs: Iterable[_M], fields: Iterable[str], *args: Any, **kwargs: Any
    ) -> int:
        fields = list(fields)
        if _TENANT_FIELDS & set(fields):
            raise CrossTenantError("Le locataire d'une ligne ne change jamais.")
        objs = list(objs)
        for obj in objs:
            _check_before_write(obj, update_fields=fields)
        # Django écrit ensuite par update(), avec des valeurs calculées par la
        # base (Case/When) que la vérification de update() refuserait. Les liens
        # de chaque ligne venant d'être vérifiés, l'écriture passe par un
        # QuerySet ordinaire, limité au locataire courant.
        # (cast : l'extension Django de mypy ne sait pas typer ce QuerySet
        # construit à la main.)
        plain = cast("models.QuerySet[_M]", models.QuerySet(self.model, using=self.db))
        return plain.filter(tenant_id=get_current_tenant_id()).bulk_update(
            objs, fields, *args, **kwargs
        )


class TenantScopedManager(models.Manager[_M]):
    """Manager par défaut des données métier : seulement le locataire courant.

    Sans locataire courant, la requête échoue (`NoCurrentTenantError`) : elle
    ne renvoie jamais les données de tous les locataires.
    """

    def get_queryset(self) -> TenantScopedQuerySet[_M]:
        return TenantScopedQuerySet(self.model, using=self._db).filter(
            tenant_id=get_current_tenant_id()
        )


class TenantScopedModel(models.Model):
    """Modèle de base de toute donnée métier (voir la docstring du module)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.PROTECT,
        # Pas d'accès inverse depuis le locataire (`tenant.records`...) : les
        # données métier se lisent toujours par le manager filtré du modèle.
        related_name="+",
        editable=False,
        verbose_name="locataire",
    )
    created_at = models.DateTimeField("créé le", auto_now_add=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    # Premier manager déclaré : c'est le manager par défaut de Django. Les
    # raccourcis (`get_object_or_404`...) et les relations passent par lui.
    objects = TenantScopedManager()

    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.check_tenant_before_write(update_fields=kwargs.get("update_fields"))
        super().save(*args, **kwargs)

    def check_tenant_before_write(
        self, update_fields: Iterable[str] | None = None
    ) -> None:
        """Vérifie, avant d'écrire, que la ligne reste dans le locataire courant.

        - Sans locataire courant : refusé (`NoCurrentTenantError`), comme une
          lecture. Même une ligne qui indique déjà son locataire ne s'écrit pas
          sans lui : une tâche qui aurait oublié d'ouvrir son locataire échoue.
        - Ligne sans locataire : elle prend le locataire courant.
        - Ligne d'un autre locataire que le locataire courant : refusée.
        - Clé étrangère vers une donnée métier d'un autre locataire : refusée.
        """
        current_tenant_id = get_current_tenant_id()
        if self.tenant_id is None:
            self.tenant_id = current_tenant_id
        elif self.tenant_id != current_tenant_id:
            raise CrossTenantError(
                "Écriture refusée : la ligne appartient à un autre locataire que "
                "le locataire courant."
            )

        fields_to_check = set(update_fields) if update_fields is not None else None
        for field in _tenant_scoped_foreign_keys(type(self)):
            if fields_to_check is not None and not (
                {field.name, field.attname} & fields_to_check
            ):
                continue
            # Ligne liée déjà chargée : son locataire est connu sans requête.
            value = (
                getattr(self, field.name)
                if field.is_cached(self)
                else getattr(self, field.attname)
            )
            _check_link(field, value, self.tenant_id)
