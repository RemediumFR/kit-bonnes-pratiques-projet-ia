"""Rend les scripts des hooks importables par les tests (ils ne forment pas un
paquet), et fournit les dépôts fictifs des tests de push_guard.py.

Les tests éprouvent toujours les valeurs du kit, même dans un dépôt qui a son
`.claude/kit.toml` : la variable `KIT_TOML` désigne ici un fichier absent, avant
tout import d'un hook, et les hooks lancés par les tests en héritent. Un test
qui éprouve kit.toml règle la variable sur son propre fichier (monkeypatch).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ABSENT_KIT_TOML = (
    Path(__file__).resolve().parent / "kit-toml-absent-pour-les-tests.toml"
)
os.environ["KIT_TOML"] = str(ABSENT_KIT_TOML)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Import placé après l'ajout du dossier des hooks au chemin, dont il dépend.
from guard_helpers import Workspace, init_repository


@pytest.fixture(scope="session")
def template_repository(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Un dépôt fictif créé une fois, copié par chaque test (chacun garde le
    sien : changer de branche dans un test ne touche pas les autres)."""
    path = tmp_path_factory.mktemp("modele") / "depot"
    init_repository(path)
    return path


@pytest.fixture
def workspace(tmp_path: Path, template_repository: Path) -> Workspace:
    """Un dépôt fictif, hors mode boosté."""
    return Workspace(tmp_path, template_repository)


@pytest.fixture
def boosted(workspace: Workspace) -> Workspace:
    """Le même dépôt, en mode boosté sur le plan d'essai."""
    workspace.activate()
    return workspace
