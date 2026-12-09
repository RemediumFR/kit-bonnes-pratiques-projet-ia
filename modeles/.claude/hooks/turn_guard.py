"""Contrôles de fin de tour (hook Stop de Claude Code).

Le format de réponse (`docs/guide-prompting.md`, « Répondre à Claude Code ») a
été oublié deux fois, la seconde après une `/security-review`
dont la consigne « rapport seul » a été suivie à la lettre. `CLAUDE.md` demande
alors un contrôle automatique plutôt qu'une phrase de plus : ce script en est
un. Décision : docs/outils.md, « Contrôles de fin de tour ».

Claude Code le lance quand Claude s'apprête à rendre la main, et lui passe en
JSON le texte du dernier message (`last_assistant_message`), le chemin du
fichier de conversation et `stop_hook_active`. Le script fait passer le tour
par une liste de contrôles (`CHECKS`). Si l'un d'eux relève un manquement, il
refuse la fin du tour (`{"decision": "block", "reason": …}`) : Claude reçoit la
raison et écrit un message de plus, qui corrige le précédent. Rien n'est
effacé ni caché : le message déjà écrit reste affiché.

Ajouter un contrôle : écrire une fonction qui reçoit le tour (`Turn`) et rend
la liste de ses manquements (vide si tout va bien), puis l'ajouter à `CHECKS`.
Les autres contrôles ne changent pas. La liste contient le contrôle du format
(décision du projet d'origine) et celui du rapport d'une session lancée en
mode boosté (décision du projet d'origine).

Interrupteur personnel : `PROJET_STOP_CHECKS=0` dans la rubrique `env` de
son `.claude/settings.local.json` coupe tous les contrôles (`PROJET` : le
préfixe du dépôt, `.claude/kit.toml`, en majuscules). Le dépôt peut aussi
couper un contrôle pour tous (`format_reponse`, `rapport_session`).

Les garde-fous (un seul refus par tour, refus au texte fixe, silence sur une
donnée incertaine ou une panne, `|| exit 1` du réglage, conversation
principale seule) et leurs raisons sont décrits à un seul endroit :
docs/outils.md, « Contrôles de fin de tour », rubrique « Conséquences ».
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from pathlib import Path

# NamedTuple plutôt que dataclass : `dataclasses` charge `inspect`, environ
# 150 ms de plus à chaque fin de tour (mesure, /simplify).
from typing import Any, Literal, NamedTuple, TextIO

# Les hooks sont lancés avec `python -I`, qui n'ajoute pas le dossier du script au
# chemin d'import : il est ajouté ici, pour trouver le module commun aux hooks,
# versionné avec ce script (aucune variable d'environnement n'est lue).
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Import placé après l'ajout du dossier au chemin : seule façon de trouver le
# module voisin sous `python -I` (ruff l'accepte après `sys.path.insert`).
from hook_support import control_enabled, kit_name, load_kit_settings, use_utf8_streams

# Nom du kit ; le préfixe du dépôt (`.claude/kit.toml`) s'y applique à l'usage
# (hook_support.kit_name).
SWITCH_VARIABLE = "PROJET_STOP_CHECKS"

# Le fichier de conversation peut dépasser 20 Mo : on le lit depuis la fin, par
# morceaux de plus en plus grands, jusqu'au début du tour.
FIRST_TAIL_BYTES = 256 * 1024

GUIDE = "docs/guide-prompting.md, « Répondre à Claude Code »"


class Turn(NamedTuple):
    """Le tour qui s'achève, tel que les contrôles le voient.

    - `last_message` : texte du dernier message de Claude, donné par Claude
      Code (`last_assistant_message`) ;
    - `texts` : textes de Claude depuis le dernier message du membre (une
      notification ou le message d'une autre session n'ouvre pas de tour),
      dans l'ordre, et toujours terminés par `last_message`. Le fichier de
      conversation étant écrit en différé, le dernier message peut y manquer :
      `run` l'ajoute donc toujours en fin de liste, quitte à ce qu'il y figure
      deux fois. None si le début du tour n'a pas pu être lu ;
    - `opening` : texte du message qui ouvre le tour (pour une session lancée,
      sa consigne) ; vide si le début du tour n'a pas pu être lu ;
    - `report_sent` : un rapport est parti par SendMessage dans le tour
      (`_is_report`).

    Un tour qui attend un travail en arrière-plan n'arrive pas jusqu'aux
    contrôles (`run`).
    """

    last_message: str
    texts: tuple[str, ...] | None
    opening: str = ""
    report_sent: bool = False


# Un contrôle reçoit le tour et rend ses manquements : des phrases fixes,
# destinées à Claude, jamais un extrait des messages.
Check = Callable[[Turn], list[str]]


# --- Contrôle du format de réponse -----------------------------------------

# Ligne d'une question du modèle : l'étiquette (« Q1 », « Q12 », « Q2a ») en
# début de ligne.
QUESTION = re.compile(r"^Q\d+[a-z]?(?!\w)")
# Proposition d'une question remplie, après l'étiquette trouvée par QUESTION :
# l'objet entre parenthèses et un éventuel effort entre crochets, puis « : ».
PROPOSAL = re.compile(r"\s*(?:\([^)]*\))?\s*(?:\[[^\]]*\])?\s*:(.*)$")
# Première personne dans une proposition (décision du projet d'origine :
# le membre renvoie le bloc du bas à Claude, qui y est donc tutoyé).
FIRST_PERSON = re.compile(
    r"(?<![\w'’])(?:je|moi|mon|ma|mes)(?![\w'’])|(?<![\w'’])j['’](?=\w)", re.IGNORECASE
)
# Passages cités, exclus de cette recherche : « … », "…" et `…`.
QUOTED = re.compile(r"«[^»]*»|\"[^\"]*\"|`[^`]*`")
EFFORT_LINE = "Effort conseillé pour la session"
# Ligne de l'effort : le libellé en début de ligne (gras éventuel retiré),
# puis le niveau, avec un point final toléré.
EFFORT_PATTERN = re.compile(rf"^{EFFORT_LINE}\s*:\s*(.*?)\s*\.?$")
# Niveaux de la grille (`docs/guide-prompting.md`, « Niveaux d'effort »).
EFFORT_LEVELS = ("Faible", "Moyen", "Élevé", "Extra", "Max")
_KNOWN_LEVELS = frozenset(level.casefold() for level in EFFORT_LEVELS)

# État de la ligne de l'effort sous un bloc (type vérifié par mypy).
EffortState = Literal["missing", "unknown_level", "ok"]
EFFORT_MISSING: EffortState = "missing"
EFFORT_UNKNOWN_LEVEL: EffortState = "unknown_level"
EFFORT_OK: EffortState = "ok"


class Template(NamedTuple):
    """Un modèle de réponse : un bloc ```text qui contient au moins une question."""

    labels: tuple[str, ...]
    # Toutes les questions finissent par « : » (modèle vide, en haut).
    empty: bool
    # Une ligne vide précède chaque question, sauf la première.
    spaced: bool
    # La ligne de l'effort conseillé sous le bloc, avant le bloc ```text
    # suivant : EFFORT_MISSING, EFFORT_UNKNOWN_LEVEL ou EFFORT_OK. Celle d'un
    # autre bloc ne compte pas : la règle veut une ligne sous chacun des deux.
    effort_below: EffortState
    # Le libellé de l'effort figure dans le bloc : le membre le recopierait.
    effort_inside: bool
    # Une proposition parle à la première personne, hors passage cité.
    first_person: bool


def templates(text: str) -> list[Template]:
    """Modèles de réponse d'un texte, dans l'ordre.

    Un bloc ```text sans ligne « Q… » (exemple de code, sortie de commande)
    n'est pas un modèle et est ignoré.
    """
    lines = text.splitlines()
    found: list[Template] = []
    index = 0
    while index < len(lines):
        if lines[index].strip() != "```text":
            index += 1
            continue
        end = index + 1
        while end < len(lines) and lines[end].strip() != "```":
            end += 1
        body = lines[index + 1 : end]
        # Zone sous le bloc : jusqu'au bloc ```text suivant, ou la fin du texte.
        following = end + 1
        while following < len(lines) and lines[following].strip() != "```text":
            following += 1
        template = _template(body, _effort_state(lines[end + 1 : following]))
        if template is not None:
            found.append(template)
        index = end + 1
    return found


def _effort_state(below: list[str]) -> EffortState:
    """État de la première ligne d'effort parmi les lignes sous un bloc."""
    for line in below:
        match = EFFORT_PATTERN.match(line.strip().strip("*_").strip())
        if match is not None:
            level = match.group(1).strip("*_ ").casefold()
            return EFFORT_OK if level in _KNOWN_LEVELS else EFFORT_UNKNOWN_LEVEL
    return EFFORT_MISSING


def _speaks_in_first_person(after_label: str) -> bool:
    """Vrai si la proposition d'une ligne « Q… » (texte après l'étiquette)
    parle à la première personne, hors passage cité."""
    match = PROPOSAL.match(after_label)
    proposal = match.group(1) if match is not None else after_label
    return FIRST_PERSON.search(QUOTED.sub("", proposal)) is not None


def _template(body: list[str], effort_below: EffortState) -> Template | None:
    """Le modèle que forme le corps d'un bloc ```text ; None sans question."""
    labels: list[str] = []
    empty = True
    spaced = True
    first_person = False
    for number, line in enumerate(body):
        match = QUESTION.match(line.strip())
        if match is None:
            continue
        # Pas avant la première question : `labels` vide, `number - 1` jamais lu.
        if labels and body[number - 1].strip():
            spaced = False
        labels.append(match.group(0))
        # Une question vide se termine par « : » sans rien après.
        if not line.rstrip().endswith(":"):
            empty = False
        first_person = first_person or _speaks_in_first_person(
            line.strip()[match.end() :]
        )
    if not labels:
        return None
    effort_inside = any(EFFORT_LINE in line for line in body)
    return Template(
        tuple(labels), empty, spaced, effort_below, effort_inside, first_person
    )


def check_format(turn: Turn) -> list[str]:
    """Le modèle de réponse : vide en haut du tour, rempli en bas, l'effort
    conseillé sous le bloc du bas, une ligne vide entre les questions.

    Rend au plus un manquement, qui réunit tous ceux du format et cite le guide.
    """
    problems = _format_problems(turn)
    if not problems:
        return []
    return [f"Format de réponse ({GUIDE}) : " + " ".join(problems)]


def _format_problems(turn: Turn) -> list[str]:
    """Manquements au format de réponse, un par règle.

    Le bloc du bas est le dernier modèle rempli du dernier message : un bloc
    d'exemple placé après lui (« Q1 (objet) : ») ne le remplace pas. Le bloc
    du haut est choisi par `_top_template` ; sans le début du tour (`texts`
    None), il est inconnu et ses règles se taisent. L'effort sous le bloc du
    haut est contrôlé aussi (décision du projet d'origine).
    """
    filled = [
        template for template in templates(turn.last_message) if not template.empty
    ]
    if not filled:
        return [
            (
                "Le modèle rempli manque en bas de ta réponse : un bloc ```text "
                "avec une ligne par question (Q1, Q2…) et ta proposition, au "
                "moins la prochaine étape (« Go pour … ? »)."
            )
        ]
    bottom = filled[-1]
    top = _top_template(turn.texts)
    # Le bloc du haut, s'il est connu et bien vide : seules ses étiquettes et
    # ses lignes vides restent alors à comparer.
    empty_top = top if top is not None and top.empty else None
    # Blocs contrôlés, pour les règles communes aux deux.
    checked = [bottom] if empty_top is None else [empty_top, bottom]
    problems: list[str] = []
    if bottom.effort_below == EFFORT_MISSING:
        problems.append(
            f"La ligne « {EFFORT_LINE} : … » manque sous le modèle rempli, "
            "hors du bloc."
        )
    if empty_top is not None and empty_top.effort_below == EFFORT_MISSING:
        problems.append(
            f"La ligne « {EFFORT_LINE} : … » manque sous le modèle vide, hors "
            "du bloc : elle se met sous chacun des deux blocs."
        )
    if any(found.effort_below == EFFORT_UNKNOWN_LEVEL for found in checked):
        problems.append(
            f"La ligne « {EFFORT_LINE} : … » doit donner un niveau de la grille : "
            + ", ".join(EFFORT_LEVELS[:-1])
            + f" ou {EFFORT_LEVELS[-1]}."
        )
    if any(found.effort_inside for found in checked):
        problems.append(
            f"La ligne « {EFFORT_LINE} : … » ne va jamais dans un bloc à copier "
            "(le membre la recopierait) : seulement dessous."
        )
    if bottom.first_person:
        problems.append(
            "Les propositions du modèle rempli s'écrivent à la deuxième personne "
            "(« corrige… », « oui »), jamais à la première : le membre te renvoie "
            "ce bloc."
        )
    if top is not None and not top.empty:
        problems.append(
            "Le modèle vide manque en haut de ta réponse : le même bloc "
            "```text, les questions sans proposition (« Q1 (objet) : »)."
        )
    if empty_top is not None and empty_top.labels != bottom.labels:
        problems.append(
            "Les questions du modèle vide (en haut) et du modèle rempli "
            "(en bas) ne sont pas les mêmes : mêmes étiquettes, dans le "
            "même ordre."
        )
    if not bottom.spaced or (empty_top is not None and not empty_top.spaced):
        problems.append(
            "Une ligne vide doit séparer chaque question de la suivante, dans "
            "les deux blocs."
        )
    return problems


def _top_template(texts: tuple[str, ...] | None) -> Template | None:
    """Bloc du haut : le dernier modèle vide placé avant le bloc du bas, et à
    défaut le premier modèle du tour ; None si le début du tour est inconnu.

    Un tour peut contenir plusieurs réponses (après une notification ou le
    message d'une autre session) : le modèle vide d'une réponse précédente ne
    vaut pas pour la dernière (faux refus). Le bloc du bas est le
    dernier modèle rempli des textes, qui finissent toujours par le dernier
    message ; un bloc d'exemple vide placé après lui est ignoré.
    """
    if texts is None:
        return None
    found = [template for text in texts for template in templates(text)]
    # Un seul passage : `top` garde le dernier modèle vide vu avant chaque
    # modèle rempli, donc, à la fin, celui d'avant le bloc du bas.
    last_empty: Template | None = None
    top: Template | None = None
    for template in found:
        if template.empty:
            last_empty = template
        else:
            top = last_empty
    if top is not None:
        return top
    return found[0] if found else None


# --- Contrôle du rapport d'une session lancée -------------------------------

# Trois sessions lancées sur trois ont rendu la main après `/security-review`
# sans envoyer leur rapport (une chaîne du projet d'origine) :
# skill `travailler-en-mode-booste`, section 8, « Rapport par SendMessage ».

# Outil d'envoi d'un message à une autre session.
SEND_TOOL = "SendMessage"
# Première ligne d'un rapport, fixée par le skill (« Rapport de la PR N
# (<plan>) »).
REPORT_TITLE = "Rapport de la PR"
# Consigne qui demande un rapport : le titre suivi d'un numéro (« 4 »,
# « #105 »). Une consigne qui décrit seulement le format (« Rapport de la PR
# N ») ne compte pas.
REPORT_REQUEST = re.compile(rf"{REPORT_TITLE} #?\d+")
# Message d'un rapport : le titre en tête, gras ou titre Markdown toléré.
REPORT_START = re.compile(rf"[\s#*_>]*{REPORT_TITLE}")
REPORT_MISSING = (
    "Rapport de la session lancée (skill travailler-en-mode-booste, section 8, "
    "« Rapport par SendMessage ») : ta consigne demande un rapport, et aucun "
    f"message « {REPORT_TITLE} … » n'est parti dans ce tour. Envoie ton rapport "
    "à la conversation validée (SendMessage), ou continue les étapes de ta "
    "consigne."
)


def check_report_sent(turn: Turn) -> list[str]:
    """Le rapport d'une session lancée par la conversation validée du mode
    boosté : une consigne qui le demande ouvre le tour, et aucun rapport n'est
    parti.

    Silencieux si le début du tour est inconnu, ou si le tour s'ouvre sur un
    autre message (le membre qui écrit lui-même à la session). Un message d'une
    autre session (relance de la conversation validée) n'ouvre pas de tour :
    le rapport envoyé plus tôt dans le tour compte toujours.
    """
    if asks_for_a_report(turn.opening) and not turn.report_sent:
        return [REPORT_MISSING]
    return []


def asks_for_a_report(opening: str) -> bool:
    """Vrai si le message qui ouvre le tour demande un rapport par SendMessage."""
    return SEND_TOOL in opening and REPORT_REQUEST.search(opening) is not None


# Les contrôles lancés à chaque fin de tour, dans l'ordre.
CHECKS: tuple[Check, ...] = (check_format, check_report_sent)
# Interrupteur de kit.toml de chaque contrôle (hook_support.CONTROLS).
CHECK_CONTROLS: dict[Check, str] = {
    check_format: "format_reponse",
    check_report_sent: "rapport_session",
}


# --- Lecture du tour -------------------------------------------------------


# Résultats d'outil qui annoncent un travail en arrière-plan, dont la fin
# arrivera par un message automatique (textes de Claude Code, version 2.1.326 ;
# s'ils changent, le contrôle redevient strict, sans jamais bloquer deux fois).
BACKGROUND_LAUNCHES = (
    "Command running in background with ID",
    "was moved to the background",
    "Async agent launched successfully",
    "Started session",
)
# Identifiant du travail lancé, dans l'annonce de son lancement (« with ID:
# b1 », « (ID: b2) », « agentId: a1 », « session_id: local_1 ») : la
# notification de sa fin le reprend (« <task-id>b1</task-id> », identifiant de
# la session dans son compte rendu).
LAUNCH_ID = re.compile(r"\b(?:ID|agentId|session_id): ([\w-]+)")
# Mots d'une notification, parmi lesquels chercher un identifiant entier
# (« b1 » n'est pas revenu parce que « b12 » l'est).
WORD = re.compile(r"[\w-]+")
# Champ `origin.kind` d'un message du membre ; un message sans ce champ (format
# plus ancien) compte aussi comme venant du membre.
HUMAN_ORIGIN = "human"
# Notification livrée pendant que Claude travaille : une entrée « attachment »
# de ce type, dont le texte est dans `prompt`.
QUEUED_COMMAND = "queued_command"
# Longueur du début d'un résultat d'outil où chercher l'annonce d'un lancement.
LAUNCH_PREFIX_CHARS = 500


class TurnLog(NamedTuple):
    """Ce que le fichier de conversation dit du tour en cours."""

    texts: tuple[str, ...]
    waiting: bool
    opening: str
    report_sent: bool


def turn_texts(transcript: Path) -> TurnLog | None:
    """Textes de Claude écrits dans le fichier depuis le début du tour, et
    attente d'un travail en arrière-plan.

    Le début du tour est le dernier message du membre dans la conversation
    principale (ni résultat d'outil, ni notification, ni message d'une autre
    session). None si le début du tour n'est pas trouvé. La lecture remonte
    jusqu'au début du tour précédent, où un travail encore attendu a pu être
    lancé (`_log_since_turn_start`).
    """
    size = transcript.stat().st_size
    chunk = FIRST_TAIL_BYTES
    while True:
        start = max(size - chunk, 0)
        with transcript.open("rb") as handle:
            handle.seek(start)
            data = handle.read()
        lines = data.split(b"\n")
        if start > 0:
            lines = lines[1:]  # première ligne coupée par le début du morceau
        # Lignes lues en JSON au fil de la remontée seulement : le début du tour
        # est souvent tout près de la fin.
        log = _log_since_turn_start(
            (
                _parse(line.decode("utf-8", errors="replace"))
                for line in reversed(lines)
            ),
            whole_file=start == 0,
        )
        if log is not None:
            return log
        if start == 0:
            return None
        chunk *= 4


def _log_since_turn_start(
    entries_from_the_end: Iterable[dict[str, Any] | None], *, whole_file: bool
) -> TurnLog | None:
    """Le tour après le dernier message du membre ; None sans ce message, ou
    si le début du tour précédent manque à un morceau qui n'est pas tout le
    fichier (`whole_file` faux : le morceau suivant, plus grand, le trouvera).

    Les entrées arrivent de la dernière à la première. Le tour attend si un
    travail lancé en arrière-plan pendant ce tour ou le précédent n'est pas
    revenu : aucune notification arrivée après son lancement ne reprend son
    identifiant. Faux refus constaté : une suite de tests lancée
    au tour précédent tournait encore. Un lancement plus ancien ne compte pas,
    pour qu'un travail jamais attendu (serveur laissé en marche) ne fasse pas
    taire le contrôle plus d'un tour. Un lancement sans identifiant lisible
    (texte de Claude Code changé) est revenu dès qu'une notification, quelle
    qu'elle soit, arrive après lui.

    Le message d'un sous-agent ou d'une autre session reçu en fin de tour est
    un message méta (`isMeta`, avec `origin`) : il compte aussi comme retour.
    Le retour d'un sous-agent arrive en deux temps, son message puis sa
    notification, et Claude peut rendre la main entre les deux : juste après
    `/security-review`, le tour paraissait attendre et les contrôles se
    taisaient (rejeu des sessions lancées d'une chaîne du projet d'origine).
    La consigne d'un skill, méta sans `origin`, ne
    compte pas.

    Relevés au même passage, pour le tour en cours seulement : le texte du
    message qui l'ouvre et l'envoi d'un rapport par SendMessage.
    """
    texts: list[str] = []
    # Mots des notifications, toujours plus récentes que l'entrée lue : un
    # ensemble, pour qu'un identifiant s'y cherche en une opération, quel que
    # soit le nombre de lancements (revue de sécurité : 200
    # lancements et 200 comptes rendus de 20 ko prenaient 20 à 30 s, au-delà
    # du délai du hook).
    returned_words: set[str] = set()
    # Tour en cours, une fois son début trouvé ; le tour précédent suit.
    turn: tuple[str, ...] | None = None
    opening = ""
    report_sent = False
    open_launch = False
    for entry in entries_from_the_end:
        if not entry or entry.get("isSidechain"):
            continue
        kind = entry.get("type")
        if kind == "assistant":
            if turn is None:
                texts.extend(reversed(_text_blocks(entry)))
                report_sent = report_sent or _sends_a_report(entry)
        elif kind == "attachment":
            for text in _queued_command_text(entry):
                returned_words.update(WORD.findall(text))
        elif kind != "user":
            continue
        elif not _is_received_message(entry):
            if entry.get("isMeta") and _origin_kind(entry) is not None:
                returned_words.update(WORD.findall(_message_text(entry)))
            open_launch = open_launch or any(
                not _is_back(launch_id, returned_words)
                for launch_id in _launched_ids(entry)
            )
        elif _origin_kind(entry) not in (None, HUMAN_ORIGIN):
            returned_words.update(WORD.findall(_message_text(entry)))
        elif turn is None:
            texts.reverse()
            turn = tuple(texts)
            opening = _message_text(entry)
        else:
            return TurnLog(turn, open_launch, opening, report_sent)
        if turn is not None and open_launch:
            # L'attente est sûre : inutile de lire plus loin.
            return TurnLog(turn, True, opening, report_sent)
    if turn is None or not whole_file:
        return None
    return TurnLog(turn, open_launch, opening, report_sent)


def _sends_a_report(entry: dict[str, Any]) -> bool:
    """Vrai si une réponse de Claude envoie un rapport par SendMessage."""
    content = _content(entry)
    return any(
        isinstance(block, dict)
        and block.get("type") == "tool_use"
        and block.get("name") == SEND_TOOL
        and isinstance(block.get("input"), dict)
        and _is_report(block["input"].get("message"))
        for block in (content if isinstance(content, list) else [])
    )


def _is_report(message: object) -> bool:
    """Vrai pour le texte d'un rapport : son titre en tête."""
    return isinstance(message, str) and REPORT_START.match(message) is not None


def _is_back(launch_id: str | None, returned_words: set[str]) -> bool:
    """Vrai si une notification reprend l'identifiant du travail, parmi les
    mots des notifications ; sans identifiant lisible, vrai dès qu'une
    notification (non vide) est arrivée."""
    if launch_id is None:
        return bool(returned_words)
    return launch_id in returned_words


def _origin_kind(entry: dict[str, Any]) -> object:
    """Le champ `origin.kind` d'une entrée (« human », « task-notification »,
    « peer »…), ou None s'il manque."""
    origin = entry.get("origin")
    return origin.get("kind") if isinstance(origin, dict) else None


def _launched_ids(entry: dict[str, Any]) -> list[str | None]:
    """Un élément par résultat d'outil de l'entrée qui annonce un travail en
    arrière-plan : l'identifiant de ce travail, ou None s'il n'est pas lisible.

    L'annonce ouvre le résultat : seul son début est fouillé, pas une longue
    sortie de commande ou un fichier lu. L'identifiant est lu juste après
    l'annonce, sur sa ligne ou la suivante (« agentId: » suit la ligne
    d'annonce) : une annonce citée (`grep` du code du hook) ne prend pas celui
    d'un exemple écrit plus bas (revue de sécurité).
    """
    found: list[str | None] = []
    for text in _tool_result_texts(entry):
        start = text[:LAUNCH_PREFIX_CHARS]
        positions = [start.find(marker) for marker in BACKGROUND_LAUNCHES]
        announced = [position for position in positions if position >= 0]
        if not announced:
            continue
        after = text[min(announced) :].split("\n", 2)[:2]
        match = LAUNCH_ID.search("\n".join(after))
        found.append(match.group(1) if match is not None else None)
    return found


def _message_text(entry: dict[str, Any]) -> str:
    """Texte d'un message reçu (texte seul, ou ses blocs de texte réunis)."""
    content = _content(entry)
    return content if isinstance(content, str) else "\n".join(_text_blocks(entry))


def _queued_command_text(entry: dict[str, Any]) -> list[str]:
    """Texte d'une notification livrée pendant que Claude travaillait (entrée
    « attachment » de type `queued_command`), ou rien."""
    attachment = entry.get("attachment")
    if not isinstance(attachment, dict) or attachment.get("type") != QUEUED_COMMAND:
        return []
    prompt = attachment.get("prompt")
    return [prompt] if isinstance(prompt, str) else []


def _tool_result_texts(entry: dict[str, Any]) -> Iterator[str]:
    """Textes des résultats d'outil d'une entrée (texte seul ou liste de blocs)."""
    content = _content(entry)
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get("type") != "tool_result":
            continue
        result = block.get("content")
        for part in result if isinstance(result, list) else [result]:
            text = part.get("text") if isinstance(part, dict) else part
            if isinstance(text, str):
                yield text


def _text_blocks(entry: dict[str, Any]) -> list[str]:
    """Blocs de texte d'un message, réponse de Claude ou message reçu (ni outil
    ni réflexion)."""
    content = _content(entry)
    if not isinstance(content, list):
        return []
    return [
        block["text"]
        for block in content
        if isinstance(block, dict)
        and block.get("type") == "text"
        and isinstance(block.get("text"), str)
    ]


def _is_received_message(entry: dict[str, Any]) -> bool:
    """Vrai pour un message reçu par Claude, faux pour un résultat d'outil.

    Un message fait d'une seule image ou d'un document, sans texte, compte :
    seul le résultat d'outil est écarté.
    """
    if entry.get("isMeta") or entry.get("isCompactSummary"):
        return False
    content = _content(entry)
    if isinstance(content, str):
        return True
    if not isinstance(content, list) or not content:
        return False
    kinds = {block.get("type") for block in content if isinstance(block, dict)}
    return "tool_result" not in kinds


def _content(entry: dict[str, Any]) -> object:
    """Contenu du message d'une entrée (texte ou liste de blocs), ou None."""
    message = entry.get("message")
    return message.get("content") if isinstance(message, dict) else None


def _parse(line: str) -> dict[str, Any] | None:
    """Une ligne JSON du fichier de conversation, ou None si elle est illisible."""
    try:
        entry = json.loads(line)
    except ValueError:
        return None
    return entry if isinstance(entry, dict) else None


# --- Point d'entrée --------------------------------------------------------


def block_output(problems: list[str]) -> dict[str, str]:
    """Sortie qui refuse la fin du tour : Claude reçoit `reason`."""
    lines = "\n".join(f"- {problem}" for problem in problems)
    return {
        "decision": "block",
        "reason": (
            "Contrôles de fin de tour (hook .claude/hooks/turn_guard.py), à "
            f"corriger avant de rendre la main :\n{lines}\n"
            "Corrige ces points, sans rien faire d'autre que ce qu'ils "
            "demandent. Ces contrôles ne refusent qu'une fois par tour."
        ),
    }


def run(
    stdin: TextIO,
    stdout: TextIO,
    environ: Mapping[str, str],
    checks: Sequence[Check] = CHECKS,
) -> None:
    """Lit l'entrée du hook, lance les contrôles, refuse la fin du tour au besoin.

    Un contrôle est sauté si la variable personnelle coupe tous les contrôles,
    ou si le dépôt le coupe dans kit.toml (`format_reponse`, `rapport_session`).
    """
    settings = load_kit_settings()
    if environ.get(kit_name(SWITCH_VARIABLE, settings), "").strip() == "0":
        return
    checks = [
        check
        for check in checks
        if CHECK_CONTROLS.get(check) is None
        or control_enabled(CHECK_CONTROLS[check], settings)
    ]
    if not checks:
        return
    payload = json.load(stdin)
    if not isinstance(payload, dict) or payload.get("stop_hook_active") is not False:
        # Absent ou vrai : soit Claude continue déjà à cause d'un hook Stop (un
        # seul refus par tour), soit l'entrée n'est pas celle attendue.
        return
    last_message = payload.get("last_assistant_message")
    if not isinstance(last_message, str):
        return
    transcript_value = payload.get("transcript_path")
    log: TurnLog | None = None
    if isinstance(transcript_value, str) and transcript_value:
        transcript = Path(transcript_value)
        if transcript.is_file():
            log = turn_texts(transcript)
    if log is not None and log.waiting:
        # Message d'attente : Claude Code relancera Claude au retour du travail
        # lancé, et ce sont les messages suivants qui seront contrôlés. Aucun
        # contrôle ne porte donc sur celui-ci.
        return
    turn = (
        Turn(last_message, None)
        if log is None
        else Turn(
            last_message, (*log.texts, last_message), log.opening, log.report_sent
        )
    )
    problems = [problem for check in checks for problem in check(turn)]
    if problems:
        json.dump(block_output(problems), stdout, ensure_ascii=False)


def main() -> int:
    """Point d'entrée du hook : une panne ne bloque jamais la fin du tour."""
    use_utf8_streams()
    try:
        run(sys.stdin, sys.stdout, os.environ)
    except Exception:  # noqa: BLE001
        # Un contrôle manqué vaut mieux qu'une fin de tour bloquée par une
        # panne : toute erreur rend le hook muet (règle ruff BLE001,
        # « exception trop large », levée ici pour cette raison).
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
