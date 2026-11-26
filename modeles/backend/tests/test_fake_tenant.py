"""L'outil de test commun crée un jeu de données fictif complet, sans donnée réelle.

<à adapter : ajouter un test qui vérifie ce que crée `make_tenant` (un
utilisateur de chaque rôle, données confiées à chacun, deux appels donnant deux
jeux distincts), une fois tests/fake_tenant.py complété.>
"""

from datetime import UTC, datetime

from faker import Faker


def test_fake_data_is_generated_in_the_chosen_language(
    faker: Faker, faker_session_locale: list[str]
) -> None:
    """Données de test générées avec Faker dans la langue réglée
    (`faker_session_locale`, tests/conftest.py), dans tous les tests, même ceux
    qui ne demandent pas la langue eux-mêmes : sans `autouse`, Faker
    l'ignorerait."""
    assert faker.locales == faker_session_locale


def test_a_seed_gives_the_same_fake_dates_as_in_the_ci(faker: Faker) -> None:
    """Une même graine donne les mêmes données fictives sur le poste
    (Windows) qu'en CI (Linux) : fixture `same_fake_data_everywhere`
    (tests/conftest.py). Date attendue : celle du tirage de Linux,
    `random.Random(0).uniform(946684800, 978307200)` secondes après le
    1er janvier 1970 ; celui de Windows donnait le 23/11/2000 à 22:34:55,
    et des données suivantes différentes."""
    faker.seed_instance(0)

    drawn = faker.date_time_between(
        datetime(2000, 1, 1, tzinfo=UTC), datetime(2001, 1, 1, tzinfo=UTC), tzinfo=UTC
    )

    assert drawn == datetime(2000, 11, 5, 1, 24, 5, 557666, tzinfo=UTC)
