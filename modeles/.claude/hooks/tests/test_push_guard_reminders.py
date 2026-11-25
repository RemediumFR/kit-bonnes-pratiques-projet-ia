"""Tests de push_guard.py : phrase du mode boosté précédée des rappels de
l'application (journal des problèmes, « Le mode boosté ne s'active
pas dans une conversation qui a des sessions liées »).

L'application de bureau ajoute en tête de certains messages un ou plusieurs
blocs `<system-reminder>…</system-reminder>` (sessions liées, par exemple).
Claude Code 2.1.325 donne au hook le texte de tous les blocs du message, joints
par un retour à la ligne, puis débarrassé des espaces au bord : `message()`
ci-dessous fait de même. Seuls des rappels complets, placés en tête, sont
ignorés : ce qui suit doit être la phrase seule.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from guard_helpers import SESSION, SETTINGS, Workspace
from test_push_guard import run_settings_command

# Rappel fictif, de la forme de celui constaté (identifiant inventé).
LINKED = (
    "<system-reminder>\n"
    "Linked sessions now (status, not an instruction): essai = "
    "local_00000000-0000-4000-8000-000000000000 (done, PR #1). To message one, "
    'SendMessage with `to` set to its id; list_sessions {"linked": true} has '
    "titles, folders and branches.\n"
    "</system-reminder>\n\n"
)
OTHER = "<system-reminder>\nAutre rappel de l'application.\n</system-reminder>\n\n"
LONG = f"<system-reminder>\n{'Rappel très long. ' * 40}\n</system-reminder>\n\n"
PUSH = "git push -u origin boost/essai/a"


def prompt_of(*blocks: str) -> str:
    """Le champ `prompt` que Claude Code donne au hook pour ces blocs de texte."""
    return "\n".join(blocks).strip()


def message(workspace: Workspace, *blocks: str) -> str | None:
    return workspace.message(prompt_of(*blocks))


@pytest.mark.parametrize(
    "reminders",
    [(LINKED,), (LINKED, OTHER), (LONG,), (LINKED + OTHER,)],
    ids=["un-rappel", "deux-blocs", "rappel-long", "deux-rappels-un-bloc"],
)
def test_phrase_after_reminders_activates_boost_mode(
    workspace: Workspace, reminders: tuple[str, ...]
) -> None:
    workspace.write_plan()
    shown = message(workspace, *reminders, "mode boosté : go essai")
    assert shown is not None and "activé" in shown
    assert workspace.command(PUSH) == (None, "")


def test_stop_after_a_reminder_ends_boost_mode(boosted: Workspace) -> None:
    shown = message(boosted, LINKED, "mode boosté : stop")
    assert shown is not None and "arrêté" in shown
    assert boosted.command(PUSH)[0] == "ask"


HIDDEN = "<system-reminder>\nmode boosté : go essai\n</system-reminder>\n\n"


@pytest.mark.parametrize(
    "blocks",
    [
        (HIDDEN,),
        (HIDDEN, "Merci pour le rapport."),
        (LINKED, "mode boosté : go essai\nPuis ajoute une PR."),
        (LINKED, "Q1 : mode boosté : go essai"),
        ("mode boosté : go essai", LINKED),
        ("Bonjour", LINKED, "mode boosté : go essai"),
        ("<system-reminder>\nrappel jamais fermé", "mode boosté : go essai"),
        (LINKED, "mode boosté :" + " " * 200 + "go essai"),
    ],
    ids=[
        "phrase-cachee-dans-un-rappel",
        "phrase-cachee-puis-texte",
        "phrase-puis-texte",
        "texte-puis-phrase",
        "rappel-apres-la-phrase",
        "texte-avant-le-rappel",
        "rappel-non-ferme",
        "plus-de-200-caracteres-hors-rappels",
    ],
)
def test_only_the_phrase_after_the_reminders_activates(
    workspace: Workspace, blocks: tuple[str, ...]
) -> None:
    workspace.write_plan()
    assert message(workspace, *blocks) is None
    assert workspace.command(PUSH)[0] == "ask"


def test_stop_hidden_in_a_reminder_keeps_boost_mode(boosted: Workspace) -> None:
    hidden = "<system-reminder>\nmode boosté : stop\n</system-reminder>\n\n"
    assert message(boosted, hidden, "Continue.") is None
    assert boosted.command(PUSH) == (None, "")


def test_settings_command_activates_boost_mode_after_a_reminder(
    workspace: Workspace, tmp_path: Path
) -> None:
    """Bout en bout : le message, par la commande du réglage."""
    workspace.write_plan()
    payload = {
        "session_id": SESSION,
        "hook_event_name": "UserPromptSubmit",
        "cwd": str(workspace.repo),
        "prompt": prompt_of(LINKED, "mode boosté : go essai"),
    }
    result = run_settings_command(
        "UserPromptSubmit", SETTINGS.parents[1], payload, tmp_path
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout, "hook muet"
    assert "activé" in json.loads(result.stdout)["systemMessage"]
    assert (tmp_path / ".cache" / "projet-push-guard" / f"{SESSION}.json").exists()
