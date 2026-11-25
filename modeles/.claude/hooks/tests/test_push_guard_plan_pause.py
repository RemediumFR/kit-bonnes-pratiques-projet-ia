"""Tests de la pause fixée par le plan et de l'empreinte du plan (push_guard.py).

Décision du projet d'origine : chaque plan du mode boosté peut
fixer sa pause par une ligne « Pause : toutes les N PR », N de 1 à 10, 5 sans
ligne ; toute autre valeur fait refuser le plan. L'empreinte du plan est
calculée sur le texte aux fins de ligne LF : un checkout Windows (CRLF) du même
plan ne suspend plus le mode boosté. Mêmes dépôts fictifs que test_push_guard.py.
"""

from __future__ import annotations

import pytest
from guard_helpers import SESSION, Workspace, plan_with


def long_pr(number: int) -> str:
    """`gh pr create` de la PR `number` du plan de `plan_with`."""
    base = "feat/base" if number == 1 else f"boost/long/pr-{number - 1}"
    return (
        f"gh pr create --head boost/long/pr-{number} --base {base} "
        '--label "mode boosté" --title t --body-file d.md'
    )


@pytest.mark.parametrize(
    "line",
    [
        "Pause : toutes les 3 PR",
        "- Pause : toutes les 3 PR.",
        "**Pause** : toutes les 3 PR",
        "Pause: toutes les 3 PR",
    ],
)
def test_plan_sets_the_pause(workspace: Workspace, line: str) -> None:
    workspace.write_plan(f"# Plan\n\n{line}\n\n" + plan_with(7), name="long")
    shown = workspace.message("mode boosté : go long")
    assert shown is not None
    assert "toutes les 3 PR ouvertes" in shown
    for number in range(1, 4):
        assert workspace.command(long_pr(number)) == (None, "")
    decision, reason = workspace.command(long_pr(4))
    assert decision == "deny"
    assert "3 PR ouvertes d'affilée" in reason


def test_pause_of_one_and_of_ten(workspace: Workspace) -> None:
    workspace.activate("Pause : toutes les 1 PR\n\n" + plan_with(12), name="long")
    assert workspace.command(long_pr(1)) == (None, "")
    assert workspace.command(long_pr(2))[0] == "deny"

    workspace.activate("Pause : toutes les 10 PR\n\n" + plan_with(12), name="long")
    for number in range(2, 12):
        assert workspace.command(long_pr(number)) == (None, "")
    decision, reason = workspace.command(long_pr(12))
    assert decision == "deny"
    assert "10 PR" in reason


def test_without_pause_line_the_pause_stays_at_five(workspace: Workspace) -> None:
    workspace.activate(plan_with(7), name="long")
    for number in range(1, 6):
        assert workspace.command(long_pr(number)) == (None, "")
    decision, reason = workspace.command(long_pr(6))
    assert decision == "deny"
    assert "5 PR" in reason


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Pause : toutes les 0 PR", "invalide"),
        ("Pause : toutes les 11 PR", "invalide"),
        ("Pause : toutes les abc PR", "invalide"),
        ("Pause : jamais", "invalide"),
        ("Pause : toutes les -2 PR", "invalide"),
        ("Pause :", "invalide"),
        ("Pause : toutes les 3 PR\nPause : toutes les 4 PR", "plusieurs lignes"),
    ],
)
def test_invalid_pause_refuses_the_plan(
    workspace: Workspace, line: str, expected: str
) -> None:
    workspace.write_plan(f"# Plan\n\n{line}\n\n" + plan_with(3), name="long")
    shown = workspace.message("mode boosté : go long")
    assert shown is not None
    assert "refusé" in shown
    assert expected in shown
    assert not (workspace.state_dir / f"{SESSION}.json").exists()
    assert workspace.command("git push -u origin boost/long/pr-1")[0] == "ask"


def test_pause_mentioned_in_a_sentence_is_not_a_pause_line(
    workspace: Workspace,
) -> None:
    """Seule une ligne qui commence par « Pause : » fixe la pause."""
    workspace.activate(
        "La pause des 5 PR reste prévue.\n\n" + plan_with(7), name="long"
    )
    for number in range(1, 6):
        assert workspace.command(long_pr(number)) == (None, "")
    assert workspace.command(long_pr(6))[0] == "deny"


def test_crlf_checkout_of_the_same_plan_keeps_boost_mode(workspace: Workspace) -> None:
    """Cas : le même plan, réécrit avec des fins de ligne CRLF,
    avait suspendu le mode boosté (« plan modifié depuis sa validation »)."""
    text = plan_with(3)
    path = workspace.write_plan(text, name="long")
    path.write_bytes(text.encode("utf-8"))  # LF, quel que soit le poste
    assert "activé" in (workspace.message("mode boosté : go long") or "")

    path.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
    assert workspace.command("git push -u origin boost/long/pr-1") == (None, "")

    path.write_bytes(
        (text + "| 4 | `boost/long/pr-4` | `boost/long/pr-3` |\n").encode()
    )
    decision, reason = workspace.command("git push -u origin boost/long/pr-1")
    assert decision == "deny"
    assert "modifié depuis sa validation" in reason
