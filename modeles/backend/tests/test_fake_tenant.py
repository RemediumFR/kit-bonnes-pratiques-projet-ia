"""L'outil de test commun crée un jeu de données fictif complet, sans donnée réelle.

<à adapter : ajouter un test qui vérifie ce que crée `make_tenant` (un
utilisateur de chaque rôle, données confiées à chacun, deux appels donnant deux
jeux distincts), une fois tests/fake_tenant.py complété.>
"""

from faker import Faker


def test_fake_data_is_generated_in_the_chosen_language(
    faker: Faker, faker_session_locale: list[str]
) -> None:
    """Données de test générées avec Faker dans la langue réglée
    (`faker_session_locale`, tests/conftest.py), dans tous les tests, même ceux
    qui ne demandent pas la langue eux-mêmes : sans `autouse`, Faker
    l'ignorerait."""
    assert faker.locales == faker_session_locale
