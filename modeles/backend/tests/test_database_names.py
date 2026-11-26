"""Nom de la base de test propre à chaque dossier (tests/database_names.py)."""

import os
from pathlib import Path

from django.db import DEFAULT_DB_ALIAS, connections

from tests.database_names import POSTGRES_NAME_LIMIT, folder_test_database_name


def test_the_same_folder_always_gets_the_same_name(tmp_path: Path) -> None:
    assert folder_test_database_name("projet", tmp_path) == folder_test_database_name(
        "projet", tmp_path
    )


def test_two_folders_get_two_names(tmp_path: Path) -> None:
    first, second = tmp_path / "principal", tmp_path / "copie"
    assert folder_test_database_name("projet", first) != folder_test_database_name(
        "projet", second
    )


def test_the_name_stays_within_the_postgres_limit(tmp_path: Path) -> None:
    name = folder_test_database_name("x" * 100, tmp_path)
    assert name.startswith("test_x")
    assert len(name) == POSTGRES_NAME_LIMIT


def test_both_accounts_use_this_folder_test_database(
    django_db_modify_db_settings: None,
) -> None:
    # Les deux comptes désignent la même base : une seule est créée.
    backend_folder = Path(__file__).resolve().parent.parent
    expected = folder_test_database_name(os.environ["APP_DB_NAME"], backend_folder)
    for alias in (DEFAULT_DB_ALIAS, "owner"):
        assert connections[alias].settings_dict["TEST"]["NAME"] == expected
