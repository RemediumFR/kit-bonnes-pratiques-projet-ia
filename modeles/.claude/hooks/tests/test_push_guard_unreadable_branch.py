"""Tests du garde-fou quand il ne sait pas lire la branche active (push_guard.py).

Revue de sécurité, faille 1 : un envoi sans branche nommée part de
la branche active du dossier visé. Quand le garde-fou ne savait pas la lire
(dossier écrit `~/…`, que Bash remplace ; terminal de l'application, qui a son
propre dossier), il concluait « pas main » et laissait passer. Il refuse
désormais, et demande de nommer la branche. Rien n'est simulé : de vrais dépôts
Git temporaires ; aucune commande testée n'est exécutée.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from guard_helpers import Workspace, git, init_repository

TERMINAL = "mcp__terminal__run_in_terminal"
UNREADABLE = "branche active"
PR_WITHOUT_HEAD = "gh pr create --title titre --body-file description.md"


@pytest.fixture
def on_main(tmp_path: Path) -> Path:
    """Un second dépôt, sur main : celui que vise la commande, alors que le
    dossier de la session (`workspace`) est sur feat/base."""
    path = tmp_path / "ailleurs"
    init_repository(path)
    git(path, "checkout", "--quiet", "-b", "main")
    return path


# Bash remplace `~` par le dossier personnel, et Git Bash un chemin `/tmp/…` par
# un dossier de son installation : le garde-fou ne sait pas où est ce dossier.
UNKNOWN_DIRECTORY_PUSHES = [
    "git -C ~/depot push",
    "git -C ~/depot push origin",
    "git -C ~/depot push origin HEAD",
    "git -C ~/depot push origin '@'",
    "git -C ~/depot push -u origin feat/x:HEAD",
    "git -C ~ push",
    "git -C dossier-absent push",
    "git -C /tmp/dossier-absent push origin HEAD",
]


@pytest.mark.parametrize("command", UNKNOWN_DIRECTORY_PUSHES)
def test_push_of_an_unreadable_active_branch_is_denied(
    workspace: Workspace, command: str
) -> None:
    decision, reason = workspace.command(command)
    assert decision == "deny"
    assert UNREADABLE in reason


@pytest.mark.parametrize("command", UNKNOWN_DIRECTORY_PUSHES)
def test_push_of_an_unreadable_active_branch_stops_the_boost_chain(
    boosted: Workspace, command: str
) -> None:
    decision, reason = boosted.command(command)
    assert decision == "deny"
    assert "Arrête la chaîne" in reason


def test_directory_named_like_a_tilde_is_not_read(workspace: Workspace) -> None:
    """Un dossier nommé `~` dans le dossier de la session n'est pas celui que
    Bash vise : sa branche, lisible, ne dit rien de l'envoi."""
    init_repository(workspace.repo / "~" / "depot")
    decision, reason = workspace.command("git -C ~/depot push")
    assert decision == "deny"
    assert UNREADABLE in reason


def test_named_branch_does_not_need_the_active_branch(workspace: Workspace) -> None:
    assert workspace.command("git -C ~/depot push -u origin feat/x") == (None, "")
    assert workspace.command("git -C ~/depot push origin HEAD:feat/x") == (None, "")
    assert workspace.command("git -C ~/depot push origin main")[0] == "deny"


def test_push_outside_a_branch_is_denied(workspace: Workspace) -> None:
    """Hors d'une branche, Git refuse lui-même un envoi sans branche nommée :
    rien d'utile n'est perdu."""
    git(workspace.repo, "checkout", "--quiet", "--detach")
    for command in ("git push", "git push origin HEAD"):
        decision, reason = workspace.command(command)
        assert decision == "deny"
        assert UNREADABLE in reason
    assert workspace.command("git push origin HEAD:feat/x") == (None, "")


def test_push_outside_a_repository_is_denied(
    workspace: Workspace, tmp_path: Path
) -> None:
    outside = tmp_path / "hors-depot"
    outside.mkdir()
    decision, reason = workspace.command("git push", cwd=outside)
    assert decision == "deny"
    assert UNREADABLE in reason


@pytest.mark.parametrize("name", ["head", "Head", "feat/x:head"])
def test_head_in_any_case_is_the_active_branch(workspace: Workspace, name: str) -> None:
    """Sous Windows et macOS, Git lit `head` comme `HEAD` (noms de fichiers sans
    casse) : `git push origin head` envoie la branche active."""
    assert workspace.command(f"git push origin {name}") == (None, "")
    git(workspace.repo, "checkout", "--quiet", "-b", "main")
    decision, reason = workspace.command(f"git push origin {name}")
    assert decision == "deny"
    assert "main" in reason


AMBIGUOUS_NAME_PUSHES = [
    "git push",
    "git push origin",
    "git push origin HEAD",
    "git push -u origin HEAD",
    "git push origin +HEAD",
    "git push origin head",
    "git push origin feat/x:HEAD",
]


@pytest.mark.parametrize("command", AMBIGUOUS_NAME_PUSHES)
def test_active_branch_with_an_ambiguous_name_is_still_main(
    workspace: Workspace, command: str
) -> None:
    """Quand une étiquette porte aussi le nom `main`, Git écrit le nom court de
    la branche active `heads/main` pour les distinguer : c'est toujours main
    (seconde revue de sécurité)."""
    git(workspace.repo, "checkout", "--quiet", "-b", "main")
    git(workspace.repo, "tag", "main")
    decision, reason = workspace.command(command)
    assert decision == "deny"
    assert "main" in reason


# --- Terminal de l'application : son propre dossier ----------------------------------


def test_terminal_push_is_read_in_the_directory_of_its_tab(
    workspace: Workspace, on_main: Path
) -> None:
    """Le dossier de la session est sur feat/base, celui du nouvel onglet sur
    main : c'est le second qui compte."""
    decision, reason = workspace.tool(
        TERMINAL, {"command": "git push", "cwd": str(on_main)}
    )
    assert decision == "deny"
    assert "main" in reason
    at_session = {"command": "git push", "cwd": str(workspace.repo)}
    assert workspace.tool(TERMINAL, at_session) == (None, "")


@pytest.mark.parametrize("command", ["git push", "git push origin HEAD"])
@pytest.mark.parametrize(
    "where",
    [
        {"tab_id": "3"},  # onglet réutilisé : dossier laissé par ses commandes
        {},  # dossier choisi par l'application
        {"cwd": "~"},
        {"cwd": "depot"},
        {"cwd": 12},
    ],
)
def test_terminal_push_from_an_unknown_directory_is_denied(
    workspace: Workspace, command: str, where: dict[str, object]
) -> None:
    decision, reason = workspace.tool(TERMINAL, {"command": command, **where})
    assert decision == "deny"
    assert UNREADABLE in reason


def test_terminal_reused_tab_ignores_the_directory_given(
    workspace: Workspace,
) -> None:
    """`cwd` ne vaut que pour un nouvel onglet : avec `tab_id`, le dossier est
    celui où les commandes précédentes ont laissé l'onglet."""
    reused = {"command": "git push", "tab_id": "3", "cwd": str(workspace.repo)}
    assert workspace.tool(TERMINAL, reused)[0] == "deny"


def test_terminal_push_of_a_named_branch_passes(workspace: Workspace) -> None:
    named = {"command": "git push -u origin feat/x", "tab_id": "3"}
    assert workspace.tool(TERMINAL, named) == (None, "")


# --- Ouverture de PR sans `--head` ---------------------------------------------------


def test_pr_of_an_unreadable_active_branch_asks_the_user(
    workspace: Workspace,
) -> None:
    """Sans `--head`, la PR est celle de la branche active. Illisible, elle est
    peut-être une branche `boost/`, qui demande la confirmation : dans le doute,
    la confirmation est demandée."""
    assert workspace.command(PR_WITHOUT_HEAD) == (None, "")
    decision, reason = workspace.tool(
        TERMINAL, {"command": PR_WITHOUT_HEAD, "tab_id": "3"}
    )
    assert decision == "ask"
    assert UNREADABLE in reason
    with_head = {"command": PR_WITHOUT_HEAD + " --head feat/x", "tab_id": "3"}
    assert workspace.tool(TERMINAL, with_head) == (None, "")
    git(workspace.repo, "checkout", "--quiet", "--detach")
    assert workspace.command(PR_WITHOUT_HEAD)[0] == "ask"
