"""Tests du contrôle du rapport d'une session lancée (turn_guard.py, hook Stop).

Une session lancée par la conversation validée du mode boosté doit envoyer son
rapport par SendMessage avant de rendre la main (skill
`travailler-en-mode-booste`, section 8). Comme dans `test_turn_guard.py`, rien
n'est simulé : de vrais fichiers de conversation au format de Claude Code
(fictifs). Les réponses de Claude respectent le format, pour que seul le
contrôle du rapport puisse refuser.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import turn_guard as tg

# Réutilisés des tests du format : la conversation fictive et une réponse
# conforme. Le fichier voisin dépasse déjà 680 lignes, d'où ce fichier à part.
from test_turn_guard import (
    BOTTOM,
    TOOL_RESULT,
    TOP,
    WHOLE,
    Conversation,
    assistant_entry,
    meta_entry,
    reason,
)

PEER_ID = "local_00000000-0000-4000-8000-000000000001"

# Une consigne de session lancée, au format de celles de la conversation validée.
ORDER = (
    "Tâche : prépare la PR 2 du plan essai-fictif, sans rien envoyer.\n"
    "À la fin, envoie ton rapport par SendMessage à "
    f"`{PEER_ID}`, titré « Rapport de la PR 2 (essai-fictif) » : branche, "
    "commits, tests."
)

REPORT = "Rapport de la PR 2 (essai-fictif) : branche boost/essai/pr2, tests au vert."


def send_message(message: str, *, sidechain: bool = False) -> dict[str, Any]:
    """Une réponse de Claude qui envoie un message à la conversation validée."""
    entry = assistant_entry("J'envoie le message.", sidechain=sidechain)
    entry["message"]["content"].append(
        {
            "type": "tool_use",
            "id": "outil-1",
            "name": tg.SEND_TOOL,
            "input": {"to": PEER_ID, "summary": "Message", "message": message},
        }
    )
    return entry


def peer_message(text: str) -> dict[str, Any]:
    """Un message de la conversation validée, reçu en fin de tour (méta)."""
    content = f'Another Claude session sent a message:\n<cross-session-message from="{PEER_ID}">\n{text}'
    return meta_entry(content, PEER_ID)


@pytest.fixture
def launched(tmp_path: Path) -> Conversation:
    """Une session lancée : sa consigne ouvre le tour, le travail commence."""
    conversation = Conversation(tmp_path)
    conversation.user(ORDER)
    conversation.claude(TOP, tool=True)
    return conversation


def sends(conversation: Conversation, message: str) -> None:
    conversation.append(send_message(message), TOOL_RESULT)


# --- Session lancée ----------------------------------------------------------


def test_session_without_report_blocks(launched: Conversation) -> None:
    """Le cas constaté dans le projet d'origine : fin du tour après /security-review,
    sans rapport."""
    text = reason(launched.stop(BOTTOM))
    assert tg.REPORT_MISSING in text
    assert "Envoie ton rapport à la conversation validée (SendMessage)" in text
    assert "continue les étapes de ta consigne" in text
    # Le format est respecté : seul le rapport manque.
    assert "Format de réponse" not in text


def test_session_with_report_passes(launched: Conversation) -> None:
    sends(launched, REPORT)
    launched.claude("Rapport envoyé.")
    assert launched.stop(BOTTOM) is None


@pytest.mark.parametrize(
    "start",
    ["**Rapport de la PR 2", "# Rapport de la PR 2", "\n  Rapport de la PR 2"],
)
def test_report_with_bold_or_title_passes(launched: Conversation, start: str) -> None:
    sends(launched, start + " (essai-fictif) : tests au vert.")
    assert launched.stop(BOTTOM) is None


def test_report_sent_before_a_relaunch_still_counts(launched: Conversation) -> None:
    """La relance de la conversation validée est le message d'une autre
    session : elle n'ouvre pas de tour, le rapport envoyé avant compte."""
    sends(launched, REPORT)
    launched.append(peer_message("Ajoute le hash du commit à ton rapport."))
    launched.claude("Hash ajouté.", tool=True)
    assert launched.stop(BOTTOM) is None


def test_relaunch_without_report_still_blocks(launched: Conversation) -> None:
    """La relance d'office (« continue l'étape suivante ») ne remplace pas le
    rapport."""
    launched.append(peer_message("Continue l'étape suivante de ta consigne."))
    launched.claude("Je continue.", tool=True)
    assert tg.REPORT_MISSING in reason(launched.stop(BOTTOM))


@pytest.mark.parametrize(
    "message",
    [
        "Question : quelle base pour la PR 2 ?",
        "Voici le résumé. Rapport de la PR 2 (essai-fictif) en pièce jointe.",
    ],
)
def test_other_message_is_not_a_report(launched: Conversation, message: str) -> None:
    sends(launched, message)
    assert tg.REPORT_MISSING in reason(launched.stop(BOTTOM))


def test_report_written_in_the_text_is_not_sent(launched: Conversation) -> None:
    """Écrit dans la réponse, le rapport n'atteint pas la conversation validée."""
    last = f"{REPORT}\n\n{BOTTOM}"
    assert tg.REPORT_MISSING in reason(launched.stop(last))


def test_report_sent_by_a_subagent_does_not_count(launched: Conversation) -> None:
    launched.append(send_message(REPORT, sidechain=True))
    assert tg.REPORT_MISSING in reason(launched.stop(BOTTOM))


def test_order_with_blocks_of_text_is_read(tmp_path: Path) -> None:
    """Une consigne en blocs (texte et image) est reconnue de même."""
    conversation = Conversation(tmp_path)
    image = {"type": "image", "source": {"type": "base64", "data": "AAAA"}}
    conversation.user([{"type": "text", "text": ORDER}, image])
    conversation.claude(TOP, tool=True)
    assert tg.REPORT_MISSING in reason(conversation.stop(BOTTOM))


# --- Garde-fous ----------------------------------------------------------------


def test_second_stop_of_the_turn_passes(launched: Conversation) -> None:
    """Un seul refus par tour : `stop_hook_active` laisse toujours passer."""
    assert launched.stop(BOTTOM) is not None
    assert launched.stop(BOTTOM, active=True) is None


def test_waiting_for_background_work_passes(launched: Conversation) -> None:
    """Pendant que les tests tournent en arrière-plan, la session attend : ce
    n'est pas la fin de son travail."""
    launched.background("Command running in background with ID: b1.")
    assert launched.stop("J'attends la fin des tests.") is None


def test_silent_when_the_turn_start_is_not_found(tmp_path: Path) -> None:
    conversation = Conversation(tmp_path)  # aucun message reçu dans le fichier
    conversation.claude("Je commence.", tool=True)
    assert conversation.stop(BOTTOM) is None


def test_member_writing_to_the_session_is_not_checked(launched: Conversation) -> None:
    """Le membre qui écrit lui-même à la session ouvre un tour sans consigne."""
    launched.claude(WHOLE)
    launched.user("Explique-moi le dernier test.", "human")
    launched.claude(TOP, tool=True)
    assert launched.stop(BOTTOM) is None


# --- Conversations ordinaires --------------------------------------------------


@pytest.mark.parametrize(
    "opening",
    [
        # Conversation ordinaire : rien ne change.
        "Une demande.",
        # Consigne qui décrit seulement le format du rapport (cette PR).
        (
            "Chaque session envoie son rapport par SendMessage, première ligne "
            "« Rapport de la PR N (<plan>) »."
        ),
        # Numéro sans SendMessage : un rapport collé par le membre, par exemple.
        "Rapport de la PR 4 (essai-fictif) : voici ce que la session a rendu.",
    ],
)
def test_opening_without_a_report_request_is_not_checked(
    tmp_path: Path, opening: str
) -> None:
    conversation = Conversation(tmp_path)
    conversation.user(opening)
    conversation.claude(TOP, tool=True)
    assert conversation.stop(BOTTOM) is None


def test_refusal_never_copies_the_order(launched: Conversation) -> None:
    """La raison est un texte fixe : rien de la consigne n'en sort."""
    text = reason(launched.stop(BOTTOM))
    assert PEER_ID not in text
    assert "essai-fictif" not in text
