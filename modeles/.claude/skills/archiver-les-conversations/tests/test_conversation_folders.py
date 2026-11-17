"""Tests de la recherche des dossiers de conversations, sur un dépôt fictif."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import conversation_folders as cf
import pytest
from conftest import MEMBER

# Dossier personnel vide pour chaque test de ce fichier (`empty_home`,
# conftest.py).
pytestmark = pytest.mark.usefixtures("empty_home")


def claude_folder_name(path: Path) -> str:
    """Nom du dossier où Claude Code range les conversations lancées dans `path`.

    Règle de Claude Code : chaque caractère autre qu'une lettre ou un chiffre du
    chemin devient « - ».
    """
    return re.sub(r"[^A-Za-z0-9]", "-", str(path.resolve()))


def git(*args: str) -> None:
    """Lance Git pour préparer un dépôt de test."""
    executable = shutil.which("git")
    assert executable is not None, "Git est nécessaire à ces tests"
    # Arguments fixes écrits dans le test, sans shell : rien d'extérieur ne peut
    # modifier la commande (règle ruff S603 levée pour cette ligne).
    subprocess.run([executable, *args], check=True, capture_output=True)  # noqa: S603


def write_launch_folder(conversations: Path, launch_folder: Path) -> None:
    """Écrit dans `conversations` une conversation lancée dans `launch_folder`."""
    entry = {"type": "user", "cwd": str(launch_folder), "sessionId": "abcdef12"}
    (conversations / "abcdef12.jsonl").write_text(
        json.dumps(entry) + "\n", encoding="utf-8"
    )


@pytest.fixture
def fake_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Dossier personnel fictif, et Git isolé de la configuration du poste."""
    home = tmp_path / "maison"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    # Git ne lit ni la configuration du poste ni celle du membre (signature des
    # commits, crochets...), et ne remonte pas au-dessus du dossier de test.
    empty_config = tmp_path / "gitconfig-vide"
    empty_config.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    for variable in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{variable}_NAME", MEMBER)
        monkeypatch.setenv(f"{variable}_EMAIL", "camille@example.test")
    return home


@dataclass
class FakeRepository:
    """Dépôt fictif : ses copies (dossier principal et copies de travail) et les
    dossiers de conversations qu'un export doit lire."""

    checkouts: dict[str, Path]
    expected_sources: list[Path]


@pytest.fixture
def repository(tmp_path: Path, fake_home: Path) -> FakeRepository:
    """Dépôt fictif avec trois copies de travail, et ses dossiers de conversations.

    Les dossiers de conversations sont ceux que Claude Code créerait : un pour le
    dossier principal, un par copie de travail (dont une rangée hors du dépôt), un
    pour une copie supprimée depuis, et deux pour d'autres projets du poste, qui
    ne doivent pas être lus : l'un sans rapport, l'autre au nom qui commence comme
    celui du dépôt.
    """
    main = tmp_path / "Depot"
    git("init", "--quiet", str(main))
    git("-C", str(main), "commit", "--quiet", "--allow-empty", "-m", "initial")
    worktrees = main / ".claude" / "worktrees"
    first = worktrees / "premiere"
    second = worktrees / "seconde"
    git("-C", str(main), "worktree", "add", "--quiet", "-b", "premiere", str(first))
    git("-C", str(main), "worktree", "add", "--quiet", "-b", "seconde", str(second))
    # Copie de travail rangée ailleurs que dans `.claude/worktrees/`.
    elsewhere = tmp_path / "Copie-ailleurs"
    git("-C", str(main), "worktree", "add", "--quiet", "-b", "ailleurs", str(elsewhere))

    projects = fake_home / ".claude" / "projects"
    expected = [
        projects / claude_folder_name(main),
        projects / claude_folder_name(first),
        projects / claude_folder_name(second),
        projects / claude_folder_name(elsewhere),
        projects / (claude_folder_name(main) + "--claude-worktrees-supprimee"),
    ]
    # Conversation lancée depuis un sous-dossier du dépôt : son dossier porte un
    # nom voisin de celui du dépôt, mais elle en fait partie.
    subfolder = main / "backend"
    expected.append(projects / claude_folder_name(subfolder))
    other_projects = [
        projects / claude_folder_name(tmp_path / "Autre"),
        # Projet voisin : son nom commence comme celui du dépôt.
        projects / claude_folder_name(tmp_path / "Depot-clients"),
    ]
    for folder in [*expected, *other_projects]:
        folder.mkdir(parents=True)
    # Seul le dossier où la conversation a été lancée distingue le sous-dossier
    # du dépôt d'un projet voisin : chacun a une conversation qui le dit.
    for launch_folder in (subfolder, tmp_path / "Depot-clients"):
        write_launch_folder(projects / claude_folder_name(launch_folder), launch_folder)
    return FakeRepository(
        checkouts={
            "main": main,
            "first": first,
            "second": second,
            "elsewhere": elsewhere,
        },
        expected_sources=expected,
    )


@pytest.mark.parametrize("start", ["main", "first", "second", "elsewhere"])
def test_default_sources_cover_main_folder_and_all_worktrees(
    repository: FakeRepository, start: str
) -> None:
    # Le script est lancé depuis le dossier principal ou depuis une copie de
    # travail : il doit lire les mêmes dossiers dans tous les cas, et jamais
    # ceux d'un autre projet, même au nom voisin.
    sources = cf.default_source_dirs(repository.checkouts[start])

    assert sorted(sources) == sorted(repository.expected_sources)


def test_default_sources_of_a_bare_repository_skip_its_parent_folder(
    tmp_path: Path, fake_home: Path
) -> None:
    # Dépôt nu (sans fichiers) et sa copie de travail, côte à côte dans un
    # dossier qui n'est pas un dépôt : les conversations lancées dans ce
    # dossier parent ne sont pas celles du dépôt.
    parent = tmp_path / "nu"
    bare = parent / "Projet.git"
    checkout = parent / "copie"
    git("init", "--quiet", "--bare", str(bare))
    git("-C", str(bare), "worktree", "add", "--quiet", "--orphan", str(checkout))
    projects = fake_home / ".claude" / "projects"
    for folder in (parent, checkout):
        (projects / claude_folder_name(folder)).mkdir(parents=True)

    sources = cf.default_source_dirs(checkout)

    assert sources == [projects / claude_folder_name(checkout)]


def test_default_sources_keep_a_worktree_path_with_a_line_separator(
    tmp_path: Path, fake_home: Path
) -> None:
    # Un chemin de copie de travail peut contenir un séparateur de ligne
    # (U+2028, permis sous Windows) : coupé à cet endroit, il désignerait le
    # dossier d'un autre projet.
    main = tmp_path / "Depot"
    git("init", "--quiet", str(main))
    git("-C", str(main), "commit", "--quiet", "--allow-empty", "-m", "initial")
    odd = tmp_path / "Autre\u2028suite"
    git("-C", str(main), "worktree", "add", "--quiet", "-b", "bizarre", str(odd))
    projects = fake_home / ".claude" / "projects"
    for folder in (main, odd, tmp_path / "Autre"):
        (projects / claude_folder_name(folder)).mkdir(parents=True)

    sources = cf.default_source_dirs(main)

    assert sorted(sources) == sorted(
        [projects / claude_folder_name(main), projects / claude_folder_name(odd)]
    )


@pytest.mark.skipif(sys.platform != "win32", reason="recherche propre à Windows")
def test_a_git_program_in_the_current_folder_is_refused(
    tmp_path: Path, fake_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Sous Windows, un programme du dossier courant passe avant ceux du poste :
    # un faux « git » posé là ne doit jamais être lancé.
    trap = tmp_path / "piege"
    trap.mkdir()
    (trap / "git.bat").write_text("@echo worktree C:/\r\n", encoding="ascii")
    monkeypatch.chdir(trap)
    monkeypatch.delenv("NoDefaultCurrentDirectoryInExePath", raising=False)

    with pytest.raises(RuntimeError):
        cf.default_source_dirs(trap)


def test_default_sources_outside_a_repository_is_an_error(
    tmp_path: Path, fake_home: Path
) -> None:
    outside = tmp_path / "pas-un-depot"
    outside.mkdir()
    with pytest.raises(RuntimeError):
        cf.default_source_dirs(outside)
