"""Tests des contrôles de fin de tour (turn_guard.py, hook Stop).

Rien n'est simulé : de vrais fichiers de conversation au format de Claude Code
(fictifs), et, pour le bout en bout, le script lancé comme le fait Claude Code.
Une « fin de tour » est un appel du hook.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import guard_helpers
import pytest
import turn_guard as tg

SCRIPT = Path(__file__).resolve().parents[1] / "turn_guard.py"
SETTINGS = guard_helpers.SETTINGS

# La ligne de l'effort conseillé, recopiée du hook : si son libellé change,
# les remplacements des tests suivent.
EFFORT = f"{tg.EFFORT_LINE} : Élevé."

TOP = f"""*Lu comme : une question.*

```text
Q1 (base de la branche) :

Q2 (Go pour le plan) :
```
{EFFORT}

Explications."""

BOTTOM = f"""Fin des explications.

```text
Q1 (base de la branche) : depuis le haut de la pile

Q2 (Go pour le plan) : oui
```
{EFFORT}

Sous-agents lancés : aucun."""

# Une réponse conforme écrite en un seul message.
WHOLE = TOP + "\n\n" + BOTTOM


def tool_result_entry(content: object = "ok") -> dict[str, Any]:
    """Le résultat d'un appel d'outil : texte seul ou liste de blocs."""
    return {
        "type": "user",
        "isSidechain": False,
        "message": {
            "role": "user",
            "content": [
                {"type": "tool_result", "tool_use_id": "outil-1", "content": content}
            ],
        },
    }


TOOL_RESULT = tool_result_entry()


def meta_entry(content: str, sender: str | None = None) -> dict[str, Any]:
    """Un message méta : consigne d'un skill, ou message d'un sous-agent ou
    d'une autre session reçu en fin de tour (`sender`), tel que Claude Code
    l'écrit."""
    entry: dict[str, Any] = {
        "type": "user",
        "isMeta": True,
        "message": {"role": "user", "content": content},
    }
    if sender is not None:
        entry["origin"] = {"kind": "peer", "from": sender}
    return entry


Q2_FILLED = "Q2 (Go pour le plan) : oui"


def bottom_with_q2(proposal: str) -> str:
    """Le bloc du bas, avec une autre proposition pour Q2."""
    assert Q2_FILLED in BOTTOM  # un remplacement sans effet fausserait le test
    return BOTTOM.replace(Q2_FILLED, f"Q2 (Go pour le plan) : {proposal}")


def assistant_entry(
    *texts: str, tool: bool = False, sidechain: bool = False
) -> dict[str, Any]:
    """Une réponse de Claude : des blocs de texte, et un appel d'outil si `tool`."""
    content: list[dict[str, Any]] = [{"type": "text", "text": t} for t in texts]
    if tool:
        content.append({"type": "tool_use", "id": "outil-1", "name": "Bash"})
    return {
        "type": "assistant",
        "isSidechain": sidechain,
        "message": {"role": "assistant", "content": content},
    }


class Conversation:
    """Une conversation fictive : son fichier, et le dernier message du tour."""

    def __init__(self, root: Path) -> None:
        self.transcript = root / "conversation.jsonl"
        self.transcript.touch()
        self.environ: dict[str, str] = {}

    def append(self, *entries: dict[str, Any]) -> None:
        with self.transcript.open("a", encoding="utf-8") as handle:
            for entry in entries:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def user(
        self,
        content: str | list[dict[str, Any]] = "Une demande.",
        origin: str | None = None,
    ) -> None:
        """Un message reçu : début d'un tour, s'il vient du membre.

        `origin` : le champ `origin.kind` que Claude Code écrit (« human »,
        « task-notification », « peer ») ; absent si None.
        """
        entry: dict[str, Any] = {
            "type": "user",
            "message": {"role": "user", "content": content},
        }
        if origin is not None:
            entry["origin"] = {"kind": origin}
        self.append(entry)

    def background(self, result: str) -> None:
        """Un appel d'outil dont le résultat annonce un travail en arrière-plan."""
        self.append(assistant_entry("Je lance le travail.", tool=True))
        self.append(tool_result_entry([{"type": "text", "text": result}]))

    def notify(self, task_id: str, *, while_working: bool = False) -> None:
        """La notification de fin d'un travail en arrière-plan, qui reprend son
        identifiant comme le fait Claude Code : un message reçu, ou, livrée
        pendant que Claude travaille (`while_working`), une entrée
        « attachment » de type `queued_command`."""
        text = (
            f"<task-notification>\n<task-id>{task_id}</task-id>\n"
            "<status>completed</status>\n</task-notification>"
        )
        if not while_working:
            self.user(text, "task-notification")
            return
        self.append(
            {
                "type": "attachment",
                "isSidechain": False,
                "attachment": {"type": "queued_command", "prompt": text},
            }
        )

    def fill(self) -> None:
        """Environ 600 ko de réponses et de résultats d'outil, plus que le
        premier morceau lu par le hook, écrits en une fois."""
        filler = "x" * 1000
        entries: list[dict[str, Any]] = []
        for _ in range(600):
            entries.append(assistant_entry(filler, tool=True))
            entries.append(TOOL_RESULT)
        self.append(*entries)

    def claude(self, *texts: str, tool: bool = False, sidechain: bool = False) -> None:
        """Une réponse de Claude : des blocs de texte, et un appel d'outil suivi
        de son résultat si `tool`."""
        self.append(assistant_entry(*texts, tool=tool, sidechain=sidechain))
        if tool:
            self.append({**TOOL_RESULT, "isSidechain": sidechain})

    def payload(self, last: str, *, active: bool = False) -> dict[str, Any]:
        return {
            "session_id": "3f2b9c1e-0000-4000-8000-000000000001",
            "transcript_path": str(self.transcript),
            "cwd": str(self.transcript.parent),
            "hook_event_name": "Stop",
            "stop_hook_active": active,
            "last_assistant_message": last,
        }

    def stop(
        self,
        last: str,
        *,
        active: bool = False,
        payload: dict[str, Any] | None = None,
        checks: tuple[tg.Check, ...] = tg.CHECKS,
    ) -> dict[str, Any] | None:
        """Une fin de tour : rend la sortie du hook, ou None s'il laisse passer."""
        stdout = io.StringIO()
        stdin = io.StringIO(json.dumps(payload or self.payload(last, active=active)))
        tg.run(stdin, stdout, self.environ, checks)
        return json.loads(stdout.getvalue()) if stdout.getvalue() else None


@pytest.fixture
def conversation(tmp_path: Path) -> Conversation:
    conversation = Conversation(tmp_path)
    conversation.user()
    return conversation


def reason(output: dict[str, Any] | None) -> str:
    assert output is not None, "le hook aurait dû refuser la fin du tour"
    assert output["decision"] == "block"
    return str(output["reason"])


# --- Réponses conformes ----------------------------------------------------------


def test_response_in_one_message_passes(conversation: Conversation) -> None:
    conversation.claude(WHOLE)
    assert conversation.stop(WHOLE) is None


def test_templates_spread_over_the_turn_pass(conversation: Conversation) -> None:
    """Le modèle vide est écrit avant les outils, le modèle rempli à la fin."""
    conversation.claude(TOP, tool=True)
    conversation.claude("Travail en cours.", tool=True)
    conversation.claude(BOTTOM)
    assert conversation.stop(BOTTOM) is None


def test_last_message_missing_from_the_file_passes(conversation: Conversation) -> None:
    """Le fichier est écrit en différé : le dernier message peut y manquer."""
    conversation.claude(TOP, tool=True)
    assert conversation.stop(BOTTOM) is None


# --- Manquements -----------------------------------------------------------------


def test_missing_bottom_template_blocks(conversation: Conversation) -> None:
    last = "Voici la réponse, sans modèle."
    conversation.claude(TOP, tool=True)
    assert "modèle rempli manque" in reason(conversation.stop(last))


def test_empty_template_at_the_bottom_blocks(conversation: Conversation) -> None:
    conversation.claude(TOP)
    assert "modèle rempli manque" in reason(conversation.stop(TOP))


def test_missing_effort_line_blocks(conversation: Conversation) -> None:
    last = BOTTOM.replace(EFFORT, "")
    conversation.claude(TOP, tool=True)
    assert "Effort conseillé pour la session" in reason(conversation.stop(last))


def test_effort_line_inside_the_block_does_not_count(
    conversation: Conversation,
) -> None:
    last = BOTTOM.replace(
        "Q2 (Go pour le plan) : oui",
        f"Q2 (Go pour le plan) : oui\n{EFFORT}",
    ).replace(f"```\n{EFFORT}", "```")
    conversation.claude(TOP, tool=True)
    assert "Effort conseillé pour la session" in reason(conversation.stop(last))


# Trous constatés : la règle veut l'effort sous chacun des deux
# blocs, jamais dedans, avec un niveau de la grille.


@pytest.mark.parametrize("spread", [False, True])
def test_missing_effort_line_under_the_top_template_blocks(
    conversation: Conversation, spread: bool
) -> None:
    """Le bloc du bas a sa ligne : elle ne vaut pas pour le bloc du haut."""
    top = TOP.replace(EFFORT, "")
    if spread:
        conversation.claude(top, tool=True)
        last = BOTTOM
    else:
        last = top + "\n\n" + BOTTOM
        conversation.claude(last)
    assert "sous le modèle vide" in reason(conversation.stop(last))


def test_effort_line_inside_the_block_blocks_even_with_one_below(
    conversation: Conversation,
) -> None:
    """Une ligne d'effort dans le bloc serait recopiée dans la réponse du membre."""
    last = BOTTOM.replace(
        "Q2 (Go pour le plan) : oui",
        f"Q2 (Go pour le plan) : oui\n\n{EFFORT}",
    )
    conversation.claude(TOP, tool=True)
    assert "dans un bloc à copier" in reason(conversation.stop(last))


@pytest.mark.parametrize("value", ["", "beaucoup", "Élevé, voire Extra"])
def test_effort_line_without_a_known_level_blocks(
    conversation: Conversation, value: str
) -> None:
    last = BOTTOM.replace(EFFORT, f"{tg.EFFORT_LINE} : {value}")
    conversation.claude(TOP, tool=True)
    assert "Faible, Moyen, Élevé, Extra ou Max" in reason(conversation.stop(last))


def test_effort_wording_inside_a_sentence_does_not_count(
    conversation: Conversation,
) -> None:
    last = BOTTOM.replace(EFFORT, f"(voir la ligne « {tg.EFFORT_LINE} : Moyen »)")
    conversation.claude(TOP, tool=True)
    assert "manque sous le modèle rempli" in reason(conversation.stop(last))


@pytest.mark.parametrize("level", ["Faible", "Moyen", "Élevé", "Extra", "Max"])
def test_every_level_of_the_grid_passes(conversation: Conversation, level: str) -> None:
    whole = WHOLE.replace(EFFORT, f"{tg.EFFORT_LINE} : {level}")
    conversation.claude(whole)
    assert conversation.stop(whole) is None


# Propositions à la deuxième personne (décision du projet d'origine) : le
# membre renvoie le bloc du bas à Claude.


@pytest.mark.parametrize(
    "proposal",
    ["je lance la PR", "Je m'en occupe", "j'ouvre la PR", "oui, à mon avis", "moi"],
)
def test_first_person_in_a_proposal_blocks(
    conversation: Conversation, proposal: str
) -> None:
    last = bottom_with_q2(proposal)
    conversation.claude(TOP, tool=True)
    assert "deuxième personne" in reason(conversation.stop(last))


@pytest.mark.parametrize(
    "proposal",
    [
        "oui",
        "corrige comme décrit, puis lance les tests",
        "garde la phrase « je reprends demain » telle quelle",
        "renomme `je_suis.py`",
        "jusqu'à la fin, majuscules comprises",
    ],
)
def test_second_person_or_quoted_first_person_passes(
    conversation: Conversation, proposal: str
) -> None:
    last = bottom_with_q2(proposal)
    conversation.claude(TOP, tool=True)
    assert conversation.stop(last) is None


def test_first_person_in_the_question_subject_passes(
    conversation: Conversation,
) -> None:
    """L'objet entre parenthèses vient du bloc du haut : seule la proposition compte."""
    top = TOP.replace("Q2 (Go pour le plan) :", "Q2 (Go pour mon plan) :")
    last = BOTTOM.replace("Q2 (Go pour le plan) : oui", "Q2 (Go pour mon plan) : oui")
    conversation.claude(top, tool=True)
    assert conversation.stop(last) is None


def test_missing_top_template_blocks(conversation: Conversation) -> None:
    conversation.claude("Je commence.", tool=True)
    assert "modèle vide manque" in reason(conversation.stop(BOTTOM))


def test_filled_template_at_the_top_is_not_the_empty_one(
    conversation: Conversation,
) -> None:
    conversation.claude(BOTTOM, tool=True)
    assert "modèle vide manque" in reason(conversation.stop(BOTTOM))


def test_different_questions_block(conversation: Conversation) -> None:
    top = TOP.replace("Q2 (Go pour le plan) :", "Q3 (Go pour le plan) :")
    conversation.claude(top, tool=True)
    assert "ne sont pas les mêmes" in reason(conversation.stop(BOTTOM))


@pytest.mark.parametrize("where", ["top", "bottom"])
def test_missing_blank_line_between_questions_blocks(
    conversation: Conversation, where: str
) -> None:
    top, bottom = TOP, BOTTOM
    if where == "top":
        top = top.replace(
            "Q1 (base de la branche) :\n\n", "Q1 (base de la branche) :\n"
        )
    else:
        bottom = bottom.replace("pile\n\nQ2", "pile\nQ2")
    conversation.claude(top, tool=True)
    assert "ligne vide" in reason(conversation.stop(bottom))


def test_several_problems_in_one_refusal(conversation: Conversation) -> None:
    last = BOTTOM.replace(EFFORT, "")
    conversation.claude("Je commence.", tool=True)
    text = reason(conversation.stop(last))
    assert "Effort conseillé" in text
    assert "modèle vide manque" in text


def test_example_template_after_the_filled_one_is_not_the_bottom(
    conversation: Conversation,
) -> None:
    """Un bloc d'exemple vide placé après le modèle rempli ne le remplace pas
    (relecture structurelle)."""
    example = "\n\nExemple de modèle vide :\n\n```text\nQ1 (objet) :\n```\n"
    conversation.claude(TOP, tool=True)
    assert conversation.stop(BOTTOM + example) is None


def test_code_block_without_questions_is_not_a_template(
    conversation: Conversation,
) -> None:
    last = "Sortie :\n\n```text\n3 passed in 0.5s\n```\n"
    conversation.claude(TOP, tool=True)
    assert "modèle rempli manque" in reason(conversation.stop(last))


# --- Garde-fous ------------------------------------------------------------------


def test_second_stop_of_the_turn_always_passes(conversation: Conversation) -> None:
    """Un seul refus par tour : pas de boucle possible."""
    last = "Toujours sans modèle."
    conversation.claude(last)
    assert conversation.stop(last) is not None
    assert conversation.stop(last, active=True) is None


def test_personal_switch_turns_the_checks_off(conversation: Conversation) -> None:
    last = "Sans modèle."
    conversation.environ[tg.SWITCH_VARIABLE] = "0"
    assert conversation.stop(last) is None


def test_top_check_is_silent_without_the_conversation_file(
    conversation: Conversation,
) -> None:
    """Sans le début du tour, seul le bas est contrôlé : le modèle vide a pu
    être écrit plus tôt, dans un message qu'on ne peut pas lire."""
    payload = conversation.payload(BOTTOM)
    payload["transcript_path"] = str(conversation.transcript.parent / "absent.jsonl")
    assert conversation.stop(BOTTOM, payload=payload) is None


def test_top_check_is_silent_when_the_turn_start_is_not_found(tmp_path: Path) -> None:
    conversation = Conversation(tmp_path)  # aucun message reçu dans le fichier
    conversation.claude("Je commence.", tool=True)
    assert conversation.stop(BOTTOM) is None


def test_tool_results_do_not_start_a_turn(conversation: Conversation) -> None:
    """Un résultat d'outil n'est pas un message reçu : le modèle vide écrit
    avant l'outil compte toujours."""
    conversation.claude(TOP, tool=True)
    conversation.claude("Suite.", tool=True)
    assert conversation.stop(BOTTOM) is None


def test_previous_turn_does_not_count(conversation: Conversation) -> None:
    """Le modèle vide d'un tour précédent ne vaut pas pour le tour en cours."""
    conversation.claude(WHOLE)
    conversation.user("Nouvelle demande.")
    conversation.claude("Je commence.", tool=True)
    assert "modèle vide manque" in reason(conversation.stop(BOTTOM))


def test_message_without_text_starts_a_turn(conversation: Conversation) -> None:
    """Une demande faite d'une seule image ouvre un tour : le modèle vide du
    tour précédent ne vaut pas pour elle (relevé par /simplify)."""
    conversation.claude(WHOLE)
    image = {"type": "image", "source": {"type": "base64", "data": "AAAA"}}
    conversation.user([image])
    conversation.claude("Je regarde l'image.", tool=True)
    assert "modèle vide manque" in reason(conversation.stop(BOTTOM))


# Travail en arrière-plan (faux refus constatés) : Claude rend la
# main en attendant, et Claude Code le relance à la fin du travail.

LAUNCHES = [
    "Command running in background with ID: b1. Output is being written to: x.",
    (
        "Command did not complete within its 300s timeout and was moved to the "
        "background (ID: b2)."
    ),
    "Async agent launched successfully.\nagentId: a1",
    'Started session "Une tâche" (session_id: local_1, name: une-tache).',
]


@pytest.mark.parametrize("launch", LAUNCHES)
def test_waiting_message_while_work_runs_in_background_passes(
    conversation: Conversation, launch: str
) -> None:
    conversation.claude(TOP, tool=True)
    conversation.background(launch)
    assert conversation.stop("J'attends la fin de la suite.") is None


@pytest.mark.parametrize("launch", LAUNCHES)
def test_waiting_for_work_launched_in_the_previous_turn_passes(
    conversation: Conversation, launch: str
) -> None:
    """Faux refus constaté : une suite de tests lancée en
    arrière-plan au tour précédent tourne encore quand le membre écrit ; le
    message qui l'attend est un message d'attente."""
    conversation.claude(TOP, tool=True)
    conversation.background(launch)
    conversation.claude("Je reviens quand la suite a fini.")
    conversation.user("Nouvelle demande.", "human")
    conversation.claude("Je règle le pilote.", tool=True)
    assert conversation.stop("J'attends la fin de la suite.") is None


def test_final_message_after_the_work_is_back_is_checked(
    conversation: Conversation,
) -> None:
    conversation.claude(TOP, tool=True)
    conversation.background(LAUNCHES[0])
    conversation.notify("b1")
    assert "modèle rempli manque" in reason(conversation.stop("Les tests passent."))


def test_work_back_in_the_previous_turn_is_not_waited_for(
    conversation: Conversation,
) -> None:
    conversation.background(LAUNCHES[0])
    conversation.notify("b1")
    conversation.claude(WHOLE)
    conversation.user("Nouvelle demande.", "human")
    assert "modèle rempli manque" in reason(conversation.stop("C'est fait."))


def test_work_launched_two_turns_ago_is_not_waited_for(
    conversation: Conversation,
) -> None:
    """Un travail jamais revenu (serveur laissé en marche) ne fait pas taire le
    contrôle plus d'un tour."""
    conversation.background(LAUNCHES[0])
    conversation.claude(WHOLE)
    conversation.user("Deuxième demande.", "human")
    conversation.claude(WHOLE)
    conversation.user("Troisième demande.", "human")
    assert "modèle rempli manque" in reason(conversation.stop("C'est fait."))


def test_work_back_while_claude_works_is_not_waited_for(
    conversation: Conversation,
) -> None:
    """Notification livrée pendant que Claude travaille : une entrée
    « attachment » de type `queued_command`, pas un message reçu."""
    conversation.background(LAUNCHES[0])
    conversation.notify("b1", while_working=True)
    conversation.claude(WHOLE)
    conversation.user("Nouvelle demande.", "human")
    assert "modèle rempli manque" in reason(conversation.stop("C'est fait."))


def test_notification_of_another_work_does_not_end_the_wait(
    conversation: Conversation,
) -> None:
    """« b1 » n'est pas revenu parce que « b12 » l'est."""
    conversation.background(LAUNCHES[0])
    conversation.notify("b12")
    conversation.user("Nouvelle demande.", "human")
    assert conversation.stop("J'attends la fin de la suite.") is None


def test_waiting_found_when_the_previous_turn_starts_far_from_the_end(
    conversation: Conversation,
) -> None:
    conversation.background(LAUNCHES[0])
    conversation.user("Nouvelle demande.", "human")
    conversation.fill()
    assert conversation.stop("J'attends la fin de la suite.") is None


def test_many_launches_and_long_reports_stay_fast(conversation: Conversation) -> None:
    """Revue de sécurité : 200 lancements suivis de 200 comptes
    rendus de 20 ko prenaient environ 29 s, au-delà du délai de 10 s du hook
    (contrôle sauté, fin du tour retardée). Seuil de 5 s, la moitié de ce
    délai : la correction met entre 0,3 et 1,4 s selon la charge du poste,
    l'ancien code bien plus de 10 s ; un seuil d'une seconde échouait parfois."""
    report = "Compte rendu. " + "x" * 20_000
    for number in range(200):
        conversation.background(
            f"Async agent launched successfully.\nagentId: a{number}"
        )
    for number in range(200):
        conversation.user(
            f"<task-notification>\n<task-id>a{number}</task-id>\n{report}",
            "task-notification",
        )
    started = time.perf_counter()
    output = conversation.stop("C'est fait.")
    assert time.perf_counter() - started < 5
    assert "modèle rempli manque" in reason(output)


def test_quoted_announcement_takes_no_id_from_further_down(
    conversation: Conversation,
) -> None:
    """Revue de sécurité : un `grep` du code du hook cite une
    annonce ; l'identifiant d'un exemple écrit plus bas n'est pas le sien. Sans
    identifiant, la première notification vaut retour."""
    quoted = (
        'turn_guard.py:336:    "Command running in background with ID",\n'
        'turn_guard.py:337:    "was moved to the background",\n'
        'turn_guard.py:338:    "Async agent launched successfully",\n'
        "turn_guard.py:339:# exemple : (ID: b2)\n"
    )
    conversation.background(quoted)
    conversation.notify("autre")
    conversation.user("Nouvelle demande.", "human")
    assert "modèle rempli manque" in reason(conversation.stop("C'est fait."))


# Annonce reconnue, mais sans identifiant lisible.
UNNAMED_LAUNCH = "Async agent launched successfully. The agent is working."


def test_launch_without_a_readable_id_is_back_with_any_notification(
    conversation: Conversation,
) -> None:
    """Si Claude Code change le texte de l'identifiant, la première
    notification qui suit le lancement vaut retour."""
    conversation.background(UNNAMED_LAUNCH)
    assert conversation.stop("J'attends la fin de la suite.") is None
    conversation.user("<task-notification>…</task-notification>", "task-notification")
    assert "modèle rempli manque" in reason(conversation.stop("C'est fait."))


def test_launch_without_a_readable_id_in_the_previous_turn_is_waited_for(
    conversation: Conversation,
) -> None:
    conversation.background(UNNAMED_LAUNCH)
    conversation.user("Nouvelle demande.", "human")
    assert conversation.stop("J'attends la fin de la suite.") is None


def test_subagent_back_before_its_notification_ends_the_wait(
    conversation: Conversation,
) -> None:
    """Le retour d'un sous-agent arrive en deux temps : son message (méta),
    puis sa notification. Claude peut rendre la main entre les deux (arrêt
    après /security-review) : le message suffit."""
    conversation.claude("Je commence.", tool=True)
    conversation.background(LAUNCHES[2])
    hand_back = 'Another Claude session sent a message:\n<agent-message from="a1">\n.'
    conversation.append(meta_entry(hand_back, "a1"))
    assert "modèle rempli manque" in reason(conversation.stop("Revue faite."))


def test_skill_instructions_do_not_end_the_wait(conversation: Conversation) -> None:
    """La consigne d'un skill est un message méta sans `origin` : pas un retour,
    même pour un lancement sans identifiant lisible."""
    conversation.claude(TOP, tool=True)
    conversation.background(UNNAMED_LAUNCH)
    conversation.append(meta_entry("Consigne du skill."))
    assert conversation.stop("J'attends le sous-agent.") is None


@pytest.mark.parametrize("kind", ["task-notification", "peer"])
def test_automatic_message_does_not_start_a_turn(
    conversation: Conversation, kind: str
) -> None:
    """Le modèle vide écrit avant l'attente compte pour le message de fin."""
    conversation.claude(TOP, tool=True)
    conversation.background(LAUNCHES[2])
    conversation.user("Un message automatique.", kind)
    assert conversation.stop(BOTTOM) is None


def test_automatic_message_keeps_the_top_check(conversation: Conversation) -> None:
    conversation.claude("Je commence.", tool=True)
    conversation.background(LAUNCHES[0])
    conversation.notify("b1")
    assert "modèle vide manque" in reason(conversation.stop(BOTTOM))


def test_second_response_in_the_turn_uses_its_own_top_template(
    conversation: Conversation,
) -> None:
    """Faux refus : après une réponse complète, un message d'une
    autre session appelle une nouvelle réponse, avec d'autres questions. Le
    modèle vide de la première réponse ne doit pas lui être comparé."""
    conversation.claude(WHOLE)
    conversation.user("Un message d'une autre session.", "peer")
    top = TOP.replace(
        "Q2 (Go pour le plan) :\n```", "Q2 (Go pour le plan) :\n\nQ3 (suite) :\n```"
    )
    bottom = BOTTOM.replace(
        "Q2 (Go pour le plan) : oui\n```",
        "Q2 (Go pour le plan) : oui\n\nQ3 (suite) : oui\n```",
    )
    last = top + "\n\n" + bottom
    conversation.claude(last)
    assert conversation.stop(last) is None


def test_message_from_the_member_with_origin_starts_a_turn(
    conversation: Conversation,
) -> None:
    conversation.claude(WHOLE)
    conversation.user("Nouvelle demande.", "human")
    conversation.claude("Je commence.", tool=True)
    assert "modèle vide manque" in reason(conversation.stop(BOTTOM))


def test_subagent_texts_are_ignored(conversation: Conversation) -> None:
    conversation.claude("Je commence.", tool=True)
    conversation.claude(TOP, sidechain=True)
    assert "modèle vide manque" in reason(conversation.stop(BOTTOM))


def test_turn_start_found_far_from_the_end(conversation: Conversation) -> None:
    conversation.claude(TOP, tool=True)
    conversation.fill()
    assert conversation.stop(BOTTOM) is None


@pytest.mark.parametrize(
    "change",
    [
        {"stop_hook_active": None},
        {"last_assistant_message": None},
        {"last_assistant_message": 42},
    ],
)
def test_unexpected_input_lets_the_turn_end(
    conversation: Conversation, change: dict[str, Any]
) -> None:
    payload = conversation.payload("Sans modèle.")
    for key, value in change.items():
        if value is None:
            del payload[key]
        else:
            payload[key] = value
    assert conversation.stop("", payload=payload) is None


def test_refusal_never_copies_the_message_text(conversation: Conversation) -> None:
    """La raison est un texte fixe : rien du message n'en sort."""
    private_text = "Dupont-Fictif 7 rue Imaginaire"
    conversation.claude(f"Je commence ({private_text}).", tool=True)
    last = BOTTOM.replace("Fin des explications.", private_text)
    output = conversation.stop(last.replace("Effort conseillé", "Effort"))
    assert private_text not in json.dumps(output, ensure_ascii=False)
    assert "Dupont" not in reason(output)


# --- Liste de contrôles extensible -------------------------------------------------


def test_a_new_check_is_added_without_touching_the_others(
    conversation: Conversation,
) -> None:
    """Un contrôle fictif ajouté à la liste : son manquement s'ajoute à ceux du
    format, qui ne changent pas."""

    def fictitious_check(turn: tg.Turn) -> list[str]:
        return (
            ["Contrôle fictif : manquement."] if "fictif" in turn.last_message else []
        )

    checks = (*tg.CHECKS, fictitious_check)
    conversation.claude(TOP, tool=True)
    assert conversation.stop(BOTTOM, checks=checks) is None

    last = BOTTOM.replace("Fin des explications.", "Un mot fictif.")
    text = reason(conversation.stop(last, checks=checks))
    bullets = [line for line in text.splitlines() if line.startswith("- ")]
    assert bullets == ["- Contrôle fictif : manquement."]

    without_effort = last.replace(EFFORT, "")
    both = reason(conversation.stop(without_effort, checks=checks))
    assert "Contrôle fictif" in both
    assert "Effort conseillé" in both


# --- Bout en bout ------------------------------------------------------------------


def run_script(stdin: str) -> subprocess.CompletedProcess[str]:
    """Lance le script comme Claude Code : JSON sur l'entrée, sortie lue."""
    environ = dict(os.environ)
    environ.pop(tg.SWITCH_VARIABLE, None)
    # Interpréteur des tests et script du dépôt, sans shell (règle ruff S603).
    return subprocess.run(  # noqa: S603
        [sys.executable, "-I", str(SCRIPT)],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=environ,
        timeout=30,
        check=False,
    )


def test_script_end_to_end(conversation: Conversation) -> None:
    conversation.claude(TOP, tool=True)
    passed = run_script(json.dumps(conversation.payload(BOTTOM)))
    assert (passed.returncode, passed.stdout) == (0, ""), passed.stderr

    refused = run_script(json.dumps(conversation.payload("Sans modèle.")))
    assert refused.returncode == 0
    assert json.loads(refused.stdout)["decision"] == "block"


@pytest.mark.parametrize("stdin", ["", "{pas du json", "[1, 2]", '"texte"'])
def test_script_never_blocks_on_bad_input(stdin: str) -> None:
    result = run_script(stdin)
    assert (result.returncode, result.stdout) == (0, "")


def settings_command() -> str:
    """La commande du hook, telle que la déclare `.claude/settings.json`."""
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    entry = settings["hooks"]["Stop"][0]["hooks"][0]
    assert entry["shell"] == "bash"
    return str(entry["command"])


def run_settings_command(
    project_dir: Path, tmp_path: Path, stdin: str = "{}"
) -> subprocess.CompletedProcess[str]:
    """Lance la commande du réglage par bash, comme Claude Code."""
    bash = shutil.which("bash")
    assert bash is not None, "bash (Git Bash sous Windows) est nécessaire à ce test"
    environ = {**os.environ, "CLAUDE_PROJECT_DIR": str(project_dir)}
    environ.update({"TMP": str(tmp_path), "TEMP": str(tmp_path)})
    environ.pop(tg.SWITCH_VARIABLE, None)
    # bash et la commande versionnée du dépôt, sans autre saisie (règle ruff S603).
    return subprocess.run(  # noqa: S603
        [bash, "-c", settings_command()],
        input=stdin,
        env=environ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )


def test_settings_command_never_blocks_when_script_is_missing(tmp_path: Path) -> None:
    """Le code 2 bloque la fin du tour. Script absent (ou Python introuvable) :
    uv ou Python sortent avec 2 ; la commande ne doit jamais."""
    empty_project = tmp_path / "projet-sans-script"
    empty_project.mkdir()
    result = run_settings_command(empty_project, tmp_path)
    assert result.returncode not in (0, 2), result.stderr


def test_settings_command_runs_the_script(
    conversation: Conversation, tmp_path: Path
) -> None:
    conversation.claude(TOP, tool=True)
    stdin = json.dumps(conversation.payload("Sans modèle."))
    result = run_settings_command(SETTINGS.parents[1], tmp_path, stdin)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["decision"] == "block"
