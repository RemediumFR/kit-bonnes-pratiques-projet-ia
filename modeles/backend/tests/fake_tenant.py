"""Outil de test commun : un jeu de données fictif complet (SQUELETTE).

Squelette à compléter avec les modèles du projet (skill ecrire-des-tests). Les
tests l'obtiennent par la fixture `make_tenant` (déclarée dans tests/conftest.py)
et importent d'ici ses types :

    from tests.fake_tenant import MakeTenant

    def test_exemple(make_tenant: MakeTenant) -> None:
        tenant_a = make_tenant()
        tenant_b = make_tenant()

Un module ordinaire plutôt que conftest.py : pytest charge conftest.py tout
seul et déconseille de l'importer.

Règles :
- données générées avec Faker (`faker`, langue réglée dans tests/conftest.py),
  jamais de donnée réelle, adresses email dans les domaines réservés aux
  exemples (example.org, example.com, example.net) ;
- mot de passe des utilisateurs fictifs tiré au hasard à chaque lancement
  (`secrets.token_urlsafe`), jamais écrit dans le dépôt ; son empreinte est
  calculée une seule fois par lancement (`functools.cache`), le calcul de
  Django étant volontairement lent ;
- un utilisateur de chaque rôle, et des données confiées à chacun, pour que les
  tests de visibilité entre rôles aient de quoi vérifier ;
- tout est créé avec les droits du compte de l'application, jamais dans
  `owner_view` (tests/database_roles.py) ;
- chaque appel crée un jeu distinct : deux appels donnent deux locataires (ou
  deux ensembles sans lien) pour les tests d'isolation.

Un test dédié (`tests/test_fake_tenant.py`) vérifie ce que l'outil crée, et que
Faker parle bien la langue réglée.

Avec le module « plusieurs entreprises clientes », le locataire se crée par
`new_tenant` (tenants/services/tenants.py), et les tests de tests/tenants/
attendent ces champs : `tenant`, `password`, `admin`, `member`, `other_member`,
`assistant` (qui assiste `member`), `users`, `records`, `member_records`.

<à adapter : modèles, rôles et données du projet ; renommer « tenant » si le
projet n'a pas plusieurs locataires.>
"""

from dataclasses import dataclass
from typing import Protocol

from faker import Faker


@dataclass(frozen=True)
class FakeTenant:
    """Jeu de données fictif complet, créé par la fixture `make_tenant`.

    Chaque champ est documenté ici (qui voit quoi, quelles données sont
    confiées à qui), pour que les tests puissent s'y fier sans relire l'outil.
    """

    # <à adapter : le locataire, un utilisateur par rôle, leurs données.>


class MakeTenant(Protocol):
    """Type de la fixture `make_tenant` : `make_tenant()` crée un jeu complet."""

    def __call__(self) -> FakeTenant: ...


def build_fake_tenant(faker: Faker) -> FakeTenant:
    """Crée un jeu de données fictif complet, avec les droits de l'application."""
    raise NotImplementedError(
        "Squelette du kit : compléter build_fake_tenant (tests/fake_tenant.py)."
    )
