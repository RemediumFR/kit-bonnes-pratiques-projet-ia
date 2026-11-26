"""Nom de la base de test, propre à chaque dossier du dépôt.

Toutes les copies de travail d'un poste (dossier principal et
.claude/worktrees/) parlent au même serveur PostgreSQL. Avec le nom par défaut
de Django (« test_ » + APP_DB_NAME), deux suites lancées en même temps dans deux
copies se disputaient la même base : la seconde la supprimait pour la recréer et
échouait (« is being accessed by other users », constaté dans le projet
d'origine ; docs/outils.md, « Une base de test par dossier »).

Le nom ajoute donc 8 caractères tirés du chemin du dossier : stable pour un
même dossier, différent d'un dossier à l'autre. Deux suites lancées dans le
même dossier se gênent toujours : c'est voulu, elles testent le même code.
"""

import hashlib
from pathlib import Path

# Longueur maximale d'un nom de base dans PostgreSQL (NAMEDATALEN - 1).
POSTGRES_NAME_LIMIT = 63
_SUFFIX_LENGTH = 8


def folder_test_database_name(database_name: str, folder: Path) -> str:
    """Nom de la base de test pour la base `database_name`, lancée depuis `folder`."""
    digest = hashlib.sha256(str(folder.resolve()).encode("utf-8")).hexdigest()
    suffix = f"_{digest[:_SUFFIX_LENGTH]}"
    prefix = f"test_{database_name}"[: POSTGRES_NAME_LIMIT - len(suffix)]
    return prefix + suffix
