"""Tests de la lecture des mots d'une commande (push_guard_shell.py).

Revue de sécurité, faille 2 : le garde-fou collait les morceaux
d'un mot comme Bash, alors que PowerShell les découpe autrement. Il lisait donc
une autre commande que celle qui partait. Chaque forme ci-dessous a été observée
dans Windows PowerShell 5.1, avec un programme qui affiche ses
arguments : le commentaire dit ce que le programme reçoit. Aucune commande
testée n'est exécutée : seule la décision du hook est lue.
"""

from __future__ import annotations

import pytest
from guard_helpers import OTHER_SESSION, PR_CREATE, SESSION, SHA, Workspace

NOT_SIMPLE = "ligne simple"
POWERSHELL_TOOLS = ["PowerShell", "mcp__terminal__run_in_terminal"]


HIDDEN_PUSHES = [
    "git push 'origin'main",  # push origin main
    'git push "origin"main',  # push origin main
    "git 'push'origin main",  # push origin main
    "git push origin 'ma\"in'",  # push origin main
    "git push origin 'x\" main \"y'",  # un seul mot, sans ses guillemets
    "git push origin ''",  # push origin : la branche active
    'git push origin ""',  # push origin : la branche active
    "git '' push origin main",  # push origin main
    "git push -o 'a \\' origin feat/x",  # push -o <tout le reste> : ni dépôt ni branche
    "git push -u.x origin feat/x",  # push -u .x origin feat/x
]


@pytest.mark.parametrize("tool", POWERSHELL_TOOLS)
@pytest.mark.parametrize("command", HIDDEN_PUSHES)
def test_push_that_powershell_cuts_differently_is_denied(
    workspace: Workspace, command: str, tool: str
) -> None:
    decision, reason = workspace.command(command, tool=tool)
    assert decision == "deny"
    assert NOT_SIMPLE in reason


@pytest.mark.parametrize("command", HIDDEN_PUSHES)
def test_push_that_powershell_cuts_differently_stops_the_boost_chain(
    boosted: Workspace, command: str
) -> None:
    decision, reason = boosted.command(command, tool="PowerShell")
    assert decision == "deny"
    assert "Arrête la chaîne" in reason


@pytest.mark.parametrize("tool", POWERSHELL_TOOLS)
@pytest.mark.parametrize(
    "command",
    [
        "gh 'pr'merge 12 --squash",  # pr merge 12 --squash
        'gh "pr"merge 12',  # pr merge 12
        "gh pr '' merge 12",  # pr merge 12 : le texte vide disparaît
        'gh pr "" merge 12',  # pr merge 12
        "gh '' pr merge 12",  # pr merge 12
    ],
)
def test_merge_that_powershell_cuts_differently_is_denied(
    boosted: Workspace, command: str, tool: str
) -> None:
    """Dans les deux modes : la session d'essai est en mode boosté, l'autre non."""
    for session in (SESSION, OTHER_SESSION):
        decision, reason = boosted.command(command, tool=tool, session=session)
        assert decision == "deny"
        assert "Fusion" in reason


def test_second_base_glued_to_the_title_is_seen_in_boost_mode(
    boosted: Workspace,
) -> None:
    """`--title 'T'--base=main` : PowerShell passe `T` puis `--base=main`, une
    seconde base que le garde-fou prenait pour la fin du titre."""
    command = PR_CREATE.replace('--title "feat: titre"', "--title 'T'--base=main")
    decision, reason = boosted.command(command, tool="PowerShell")
    assert decision == "deny"
    assert NOT_SIMPLE in reason
    assert boosted.command(PR_CREATE, tool="PowerShell") == (None, "")


# Un mot nu, ou un seul texte entre guillemets : PowerShell le passe tel quel.
@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin 'feat/x'",
        'git push -u origin "feat/x" 2>&1 | Select-Object -Last 3',
        "git -C . --no-pager push origin feat/v1.2",
        f"git push --force-with-lease=feat/v1.2:{SHA} origin feat/v1.2",
        "gh pr create --head feat/x --title 'docs: un titre' --body-file d.md",
        'gh pr create --head feat/x --title "docs: l\'envoi" --body-file d.md',
        (
            "gh pr create --head feat/x --title titre "
            "--body-file 'C:\\Users\\exemple\\une description.md'"
        ),
    ],
)
def test_one_piece_words_pass_in_powershell(workspace: Workspace, command: str) -> None:
    assert workspace.command(command, tool="PowerShell") == (None, "")


# Formes que PowerShell 5.1 passe autrement qu'écrites, ou que le garde-fou ne
# cherche plus à suivre : refusées, la commande se réécrit en mots d'un morceau.
@pytest.mark.parametrize(
    "command",
    [
        "gh pr create --head feat/x --title='T' --body-file d.md",
        "gh pr create --head feat/x --title 'corrige \"x\"' --body-file d.md",
        'gh pr create --head feat/x --title t --body "" --body-file d.md',
        "gh pr create --head feat/x --title t --body-file 'C:\\Users\\exemple\\'",
        "git push origin feat/x:'y'",
        "git -C'.' push origin feat/x",
        "git -C. push origin feat/x",
    ],
)
def test_words_in_several_pieces_are_denied_in_powershell(
    workspace: Workspace, command: str
) -> None:
    decision, reason = workspace.command(command, tool="PowerShell")
    assert decision == "deny"
    assert NOT_SIMPLE in reason


def test_bash_still_glues_the_pieces_of_a_word(workspace: Workspace) -> None:
    """Bash colle vraiment les morceaux : ces formes y gardent leur sens."""
    assert workspace.command("git push -u origin 'feat'/x") == (None, "")
    glued = "gh pr create --head feat/x --title='un titre' --body-file d.md"
    assert workspace.command(glued) == (None, "")
    decision, reason = workspace.command("git push origin 'ma'in")
    assert decision == "deny"
    assert "main" in reason


def test_empty_quoted_word_is_a_word_in_bash(workspace: Workspace) -> None:
    """Bash passe `""` à Git, pour qui `-C ""` ne change pas de dossier : le
    garde-fou perdait ce mot vide, lisait `-C push`, et ne voyait plus d'envoi."""
    decision, reason = workspace.command('git -C "" push origin main')
    assert decision == "deny"
    assert "main" in reason
    assert workspace.command('git -C "" push origin feat/x') == (None, "")
    assert workspace.command('git -C "" push origin main', tool="PowerShell")[0] == (
        "deny"
    )


@pytest.mark.parametrize(
    "command",
    [
        'gh pr "" merge --squash',
        'gh "" pr merge --squash',
        "gh pr '' merge 12",
    ],
)
def test_merge_around_an_empty_word_is_denied_in_bash(
    boosted: Workspace, command: str
) -> None:
    """Bash passe le mot vide à `gh`, qui le saute lui-même pour trouver sa
    sous-commande : `gh pr "" merge` fusionne (seconde revue de sécurité)."""
    for session in (SESSION, OTHER_SESSION):
        decision, reason = boosted.command(command, session=session)
        assert decision == "deny"
        assert "Fusion" in reason


def test_empty_text_given_to_an_option_passes_in_bash(workspace: Workspace) -> None:
    command = 'gh pr create --head feat/x --title titre --body "" --body-file d.md'
    assert workspace.command(command) == (None, "")


WAIT_FOR_PR = (
    'until [ "$(gh pr view 12 --json state -q .state)" != "" ]; do sleep 30; done'
)


# Commandes sans envoi ni fusion : les guillemets collés ou vides n'y gênent pas.
@pytest.mark.parametrize(
    ("command", "tool"),
    [
        ("git commit -m 'explique gh pr merge'", "PowerShell"),
        ("git log --oneline --grep='push'", "PowerShell"),
        ("'push'.Length; git status", "PowerShell"),
        ("(git branch --show-current) -replace 'feat/pr-',''", "PowerShell"),
        ("gh pr view 12 --json title --jq '.title | test(\"x\")'", "PowerShell"),
        ("gh pr comment 12 --body ''", "PowerShell"),
        ('tail -f "$JOURNAL"/sortie.log | grep --line-buffered merge', "Monitor"),
        (WAIT_FOR_PR, "Monitor"),
    ],
)
def test_quotes_in_other_commands_are_not_denied(
    workspace: Workspace, command: str, tool: str
) -> None:
    assert workspace.command(command, tool=tool) == (None, "")
