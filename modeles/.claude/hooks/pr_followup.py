"""Suite de l'ouverture d'une PR : étapes à faire, état, refus du second envoi.

Règle (skill `preparer-la-pr`, section 6, étape 3) : après l'ouverture d'une PR
viennent, dans l'ordre, le renommage de la conversation, l'archive des
conversations, le comptage des jetons, la ligne de `docs/bienvenue.md`, puis le
second envoi. Dans le projet d'origine, à l'ouverture d'une PR, Claude a oublié
les trois premières alors que la règle existait : `CLAUDE.md` demande alors un
contrôle automatique plutôt qu'une phrase de plus. Ce module en est le cœur ;
deux hooks s'en servent :

- `pr_followup_guard.py` (PostToolUse) : après une ouverture de PR réussie, ou le
  passage d'une PR réservée en « prête à relire », note la PR à suivre et
  rappelle les étapes avec son numéro ; après un renommage de la conversation,
  le note ;
- `push_guard.py` (PreToolUse) : refuse l'envoi d'une branche dont la suite
  n'est pas finie (`check_followup`), et retire de l'état une PR dont la
  suite est finie, une fois l'envoi accepté.

Une étape compte comme faite sur une preuve, jamais sur la parole de Claude :

- renommage : l'outil de l'application qui renomme la conversation elle-même
  (`session_id` « self »), avec un titre « PR #N… » (noté par le hook) ;
- archive et jetons : un commit de la branche, après le début de la suite, qui
  touche `docs/archives/conversations/` ou `docs/consommation-ia/` ;
- `docs/bienvenue.md` : une ligne ajoutée depuis le début de la suite, qui cite
  `#N`.

Une étape refusée par son contrôle (archive refusée par `stack_check.py`) ou
remise à plus tard s'inscrit dans la description de la PR, visible de toute
l'équipe (règle), par une case qui commence par un marqueur fixe
(décision du projet d'origine, après la relecture structurelle : des
mots cherchés n'importe où dans la case laissaient passer « archive : en
attente de l'ouverture », écrit naturellement dans une réservation) :

- `- [ ] Reporté — <étape> : <raison>` (case non cochée, raison non vide) ;
- `- [ ] Sans objet — <étape>` (cochée ou non).

La description est lue sur GitHub au moment de l'envoi. Les cases de la
description d'une réservation (texte exact dans le skill
`preparer-une-modification`, section 7) ne commencent par aucun marqueur : un
test vérifie qu'elles ne valent pas report.

Réservation (skill `preparer-une-modification`, section 7) : une PR ouverte avec
l'étiquette `en-preparation` ne demande d'abord que le renommage. La suite
complète commence à son passage en « prête à relire » (retrait de l'étiquette) ;
si le hook ne l'a pas vu passer, l'envoi le découvre sur GitHub (étiquette
absente) et exige alors toute la suite.

Mode boosté : le renommage se fait en fin de chaîne (skill
`travailler-en-mode-booste`), il n'est pas exigé pour une branche `boost/`.

L'état (PR suivies, par branche) est un petit fichier JSON dans son propre
dossier (`~/.cache/projet-pr-followup/`), propre à l'utilisateur et hors
du dépôt, commun à toutes les conversations et copies de travail du poste : la
suite d'une PR peut se finir dans une autre conversation que son ouverture.
Une PR dont la suite est finie en sort : ses envois suivants ne coûtent plus
qu'une lecture du fichier.

Limites (docs/outils.md, « Suite de l'ouverture d'une PR ») : après l'intégration
de la PR du dessous (fusion en cascade) ou une repose, les commits comparés au
point de départ peuvent compter un commit d'archive de la PR du dessous ; un `gh pr edit` que le lecteur de
commandes ne sait pas lire n'est pas vu (l'envoi suivant le rattrape par
l'étiquette lue sur GitHub).
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from hook_support import (
    read_state,
    run_git,
    run_program,
    safe_name,
    user_state_dir,
    write_state,
)
from push_guard_plan import BOOST_PREFIX

FILE_NAME = "suites-de-pr.json"

# Même nom que dans stack_check.py (skill archiver-les-conversations), qui ne
# peut pas être importé d'ici : un test vérifie que les deux restent égaux.
RESERVED_LABEL = "en-preparation"
ARCHIVE_DIR = "docs/archives/conversations"
TOKENS_DIR = "docs/consommation-ia"
WELCOME_FILE = "docs/bienvenue.md"
GUIDE = "skill preparer-la-pr, section 6, étape 3"

# Délai de lecture de la PR sur GitHub, au moment de l'envoi.
GH_TIMEOUT = 15


def default_path() -> Path:
    """Fichier d'état, dans un dossier propre à ce hook (hook_support)."""
    return (
        user_state_dir("projet-pr-followup") / FILE_NAME
    )  # <à adapter : nom du projet>


class Step(Enum):
    """Les étapes de la suite, dans l'ordre du skill."""

    RENAME = "renommage de la conversation"
    ARCHIVE = "archive des conversations"
    TOKENS = "comptage des jetons"
    WELCOME = "ligne de la PR dans docs/bienvenue.md"


# Mot qui désigne l'étape dans une case de la description (en minuscules).
KEYWORDS = {
    Step.RENAME: "renomm",
    Step.ARCHIVE: "archive",
    Step.TOKENS: "jetons",
    Step.WELCOME: "bienvenue",
}

# Une case de liste Markdown : `- [ ] texte` ou `* [x] texte`.
CHECKBOX = re.compile(r"^\s*[-*]\s*\[(?P<mark>[ xX])\]\s*(?P<text>.*)$")

# Marqueur fixe en tête de case : « Reporté — <étape> : <raison> » ou « Sans
# objet — <étape> ». Tiret long, demi-long ou simple, majuscule facultative.
DEFERRAL = re.compile(
    r"(?P<kind>reporté|sans objet)\s*[—–-]\s*(?P<steps>[^:]*?)\s*"
    r"(?::\s*(?P<reason>.*?))?\s*$",
    re.IGNORECASE,
)

HOW_TO_DEFER = (
    "Une étape refusée par son contrôle (archive refusée par stack_check.py) "
    "ou remise à plus tard s'inscrit dans la description de la PR, par une case "
    "« - [ ] Reporté — <étape> : <raison> » (une étape sans objet : "
    "« - [ ] Sans objet — <étape> ») ; préviens alors l'utilisateur."
)


class FollowUpStateError(ValueError):
    """Fichier d'état présent mais illisible."""


@dataclass
class FollowUp:
    """Une PR dont la suite est attendue.

    `base` : commit de la branche au début de la suite (ouverture, ou passage
    en « prête à relire ») ; les preuves sont cherchées après lui.
    `reserved` : PR de réservation, pas encore passée en « prête à relire ».
    `started` : date du début de la suite, pour qui lit le fichier (aucune
    décision n'en dépend).
    """

    number: int
    reserved: bool
    base: str
    renamed: bool = False
    started: str = ""


def labels_of(values: Iterable[str]) -> set[str]:
    """Étiquettes d'options `--label a,b` (ou `--remove-label`), une ou plusieurs."""
    return {part.strip() for value in values for part in value.split(",")}


# --- État ---------------------------------------------------------------------------


def load(path: Path) -> dict[str, FollowUp]:
    """Les PR suivies, par branche ; {} sans fichier ; FollowUpStateError si
    le fichier existe mais ne se lit pas (jamais pris pour « rien à suivre »)."""
    if not path.exists():
        return {}
    unreadable = FollowUpStateError(f"fichier d'état illisible : {path}")
    raw = read_state(path)
    entries = raw.get("followups") if raw is not None else None
    if not isinstance(entries, dict):
        raise unreadable
    followups: dict[str, FollowUp] = {}
    for branch, entry in entries.items():
        try:
            followup = FollowUp(**entry)
        except TypeError as error:
            raise unreadable from error
        valid = (
            isinstance(branch, str)
            and isinstance(followup.number, int)
            and not isinstance(followup.number, bool)
            and isinstance(followup.reserved, bool)
            and isinstance(followup.base, str)
            and isinstance(followup.renamed, bool)
        )
        if not valid:
            raise unreadable
        followups[branch] = followup
    return followups


def save(path: Path, followups: dict[str, FollowUp]) -> None:
    data = {branch: asdict(followup) for branch, followup in followups.items()}
    write_state(path, {"followups": data})


def start(path: Path, branch: str, number: int, *, reserved: bool, base: str) -> None:
    """Commence (ou recommence) le suivi de la PR de la branche.

    Un renommage déjà noté pour ce même numéro est gardé : la conversation
    renommée à la réservation n'a pas à l'être de nouveau au passage.
    """
    followups = load(path)
    previous = followups.get(branch)
    renamed = previous is not None and previous.number == number and previous.renamed
    now = datetime.now(UTC).isoformat(timespec="seconds")
    followups[branch] = FollowUp(number, reserved, base, renamed, now)
    save(path, followups)


def finish(path: Path, branch: str) -> None:
    """Retire la PR de la branche : sa suite est finie."""
    followups = load(path)
    if followups.pop(branch, None) is not None:
        save(path, followups)


def find(path: Path, number: int) -> str | None:
    """La branche suivie pour la PR `number`, ou None."""
    for branch, followup in load(path).items():
        if followup.number == number:
            return branch
    return None


def names_pr(title: str, number: int) -> bool:
    """Le titre suit la règle « PR #N : sujet » (ou « PR #19, #38 : … »)."""
    return (
        title.startswith("PR #") and re.search(rf"#{number}(?!\d)", title) is not None
    )


def mark_renamed(path: Path, title: str) -> None:
    """Note le renommage pour chaque PR suivie que le titre nomme."""
    followups = load(path)
    changed = False
    for followup in followups.values():
        if names_pr(title, followup.number):
            followup.renamed = changed = True
    if changed:
        save(path, followups)


# --- Preuves ------------------------------------------------------------------------


def _rename_done(branch: str, followup: FollowUp) -> bool:
    """Renommage noté, ou non exigé : en mode boosté, il se fait en fin de chaîne."""
    return followup.renamed or branch.startswith(BOOST_PREFIX)


def _touched_folders(directory: Path, base: str, branch: str) -> set[str]:
    """Les dossiers de preuve (archive, jetons) touchés par un commit de la
    branche après `base` : un seul lancement de Git pour les deux."""
    names = run_git(
        directory,
        "log",
        "--format=",
        "--name-only",
        f"{base}..refs/heads/{branch}",
        "--",
        ARCHIVE_DIR,
        TOKENS_DIR,
    )
    files = names.splitlines() if names else []
    return {
        folder
        for folder in (ARCHIVE_DIR, TOKENS_DIR)
        if any(name.startswith(f"{folder}/") for name in files)
    }


def _welcome_added(directory: Path, base: str, branch: str, number: int) -> bool:
    """Une ligne ajoutée à docs/bienvenue.md depuis `base` cite `#N`."""
    diff = run_git(directory, "diff", base, f"refs/heads/{branch}", "--", WELCOME_FILE)
    if diff is None:
        return False
    cites = re.compile(rf"#{number}(?!\d)")
    return any(
        line.startswith("+") and not line.startswith("+++") and cites.search(line)
        for line in diff.splitlines()
    )


def missing_steps(directory: Path, branch: str, followup: FollowUp) -> list[Step]:
    """Les étapes de la suite complète sans preuve dans Git ni dans l'état."""
    touched = _touched_folders(directory, followup.base, branch)
    done = {
        Step.RENAME: _rename_done(branch, followup),
        Step.ARCHIVE: ARCHIVE_DIR in touched,
        Step.TOKENS: TOKENS_DIR in touched,
        Step.WELCOME: _welcome_added(directory, followup.base, branch, followup.number),
    }
    return [step for step in Step if not done[step]]


def deferred_steps(body: str) -> set[Step]:
    """Les étapes reportées ou sans objet, d'après les cases de la description
    de la PR qui commencent par le marqueur fixe (`DEFERRAL`)."""
    deferred: set[Step] = set()
    for line in body.splitlines():
        box = CHECKBOX.match(line)
        marker = DEFERRAL.match(box["text"]) if box else None
        if box is None or marker is None:
            continue
        # Un report dit pourquoi, et se coche une fois l'étape faite : coché
        # ou sans raison, il ne vaut pas report.
        postponed = marker["kind"].lower() == "reporté"
        reason = (marker["reason"] or "").strip()
        if postponed and (box["mark"] != " " or not reason):
            continue
        steps = marker["steps"].lower()
        deferred |= {step for step, word in KEYWORDS.items() if word in steps}
    return deferred


def pr_view(directory: Path, number: int) -> dict[str, Any] | None:
    """Étiquettes et description de la PR lues sur GitHub ; None si `gh` n'a
    pas répondu. Remplacée dans les tests."""
    try:
        result = run_program(
            "gh",
            ["pr", "view", str(number), "--json", "labels,body"],
            cwd=directory,
            timeout=GH_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result is None or result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _labels(view: dict[str, Any]) -> set[str]:
    labels = view.get("labels")
    if not isinstance(labels, list):
        return set()
    return {
        label["name"]
        for label in labels
        if isinstance(label, dict) and isinstance(label.get("name"), str)
    }


# --- Messages -----------------------------------------------------------------------


def reminder(number: int, branch: str) -> str:
    """Rappel de la suite complète, après l'ouverture finale."""
    rename = (
        "1. (mode boosté : renommage en fin de chaîne)"
        if branch.startswith(BOOST_PREFIX)
        else (
            f"1. renommer la conversation « PR #{number} : sujet » (outil "
            "mcp__ccd_session_mgmt__set_session_title, session_id « self ») ;"
        )
    )
    return (
        f"PR #{number} ouverte (branche {safe_name(branch)}). Suite à faire "
        f"maintenant, dans l'ordre ({GUIDE}) : {rename} 2. archive des "
        "conversations, si le membre les archive (skill "
        "archiver-les-conversations), commit à part ; 3. comptage des jetons "
        "(même skill), commit à part ; 4. ligne de la PR dans docs/bienvenue.md "
        f"avec #{number}, commit à part ; puis le second envoi. {HOW_TO_DEFER} "
        "Le hook push_guard refuse le second envoi de cette branche tant qu'une "
        "étape n'est ni faite ni inscrite dans la description."
    )


def reservation_reminder(number: int, branch: str) -> str:
    """Rappel après une réservation (étiquette `en-preparation`)."""
    return (
        f"Place réservée par la PR #{number} (branche {safe_name(branch)}, "
        f"étiquette {RESERVED_LABEL}). Renomme maintenant la conversation "
        f"« PR #{number} : sujet » (outil mcp__ccd_session_mgmt__set_session_title, "
        "session_id « self »), puis commence le travail (skill "
        "preparer-une-modification, section 7). L'archive, les jetons et "
        "docs/bienvenue.md viendront au passage en « prête à relire » "
        f"(gh pr edit {number} --remove-label {RESERVED_LABEL} …), avant le "
        "second envoi."
    )


def unverified(what: str) -> str:
    """Avertissement quand le hook n'a pas pu noter la PR (`what` : ce qui
    vient peut-être de se passer) : jamais de silence."""
    return (
        f"{what}, mais le hook n'a pas pu lire son numéro, sa branche ou son "
        f"dernier commit. Fais la suite à la main ({GUIDE}) et préviens "
        "l'utilisateur : le second envoi ne sera pas vérifié."
    )


# --- Refus de l'envoi ---------------------------------------------------------------


@dataclass(frozen=True)
class Verdict:
    """Ce que dit le contrôle d'un envoi : un refus, ou la suite finie (la PR
    sort alors de l'état, écrit par push_guard.py une fois l'envoi accepté)."""

    refusal: str | None = None
    finished: bool = False


def check_followup(path: Path, branch: str, directory: Path | None) -> Verdict:
    """Contrôle de l'envoi de la branche : refusé si la suite de sa PR n'est
    pas finie ; `finished` si elle l'est (étapes faites ou reportées dans la
    description). Ne fait que lire : l'état n'est écrit qu'après la décision."""
    try:
        followups = load(path)
    except FollowUpStateError as error:
        return Verdict(
            f"Envoi refusé : l'état de la suite des PR ne se lit pas ({error}). "
            "Préviens l'utilisateur : il vérifie ce fichier avant de le corriger "
            "ou de le supprimer."
        )
    followup = followups.get(branch)
    if followup is None:
        return Verdict()
    number = followup.number
    if directory is None:
        return Verdict(
            f"Envoi de {safe_name(branch)} refusé : la suite de la PR #{number} est "
            "à vérifier, et le dossier de la commande est inconnu du garde-fou. "
            "Lance l'envoi avec l'outil Bash ou PowerShell, dans la copie de "
            "travail de la branche."
        )
    # La PR n'est lue sur GitHub qu'au besoin, et une seule fois par envoi.
    view: dict[str, Any] | None = None
    if followup.reserved:
        if not _rename_done(branch, followup):
            return Verdict(_refusal(branch, number, [Step.RENAME], reserved=True))
        view = pr_view(directory, number)
        if view is None:
            return Verdict(_unreadable(branch, number))
        if RESERVED_LABEL in _labels(view):
            return Verdict()  # toujours en préparation : envoi de travail
    missing = missing_steps(directory, branch, followup)
    if missing:
        if view is None:
            view = pr_view(directory, number)
        if view is None:
            return Verdict(_unreadable(branch, number))
        body = view.get("body")
        deferred = deferred_steps(body) if isinstance(body, str) else set()
        missing = [step for step in missing if step not in deferred]
    if missing:
        return Verdict(_refusal(branch, number, missing, reserved=False))
    return Verdict(finished=True)


def _refusal(branch: str, number: int, missing: list[Step], *, reserved: bool) -> str:
    listed = " ; ".join(step.value for step in missing)
    where = (
        "la réservation de sa place dans la pile (skill "
        "preparer-une-modification, section 7)"
        if reserved
        else f"l'ouverture de la PR #{number} ({GUIDE})"
    )
    return (
        f"Envoi de {safe_name(branch)} refusé : la suite de {where} n'est pas "
        f"finie. Manque : {listed}. Fais ces étapes, puis relance l'envoi. "
        f"{HOW_TO_DEFER}"
    )


def _unreadable(branch: str, number: int) -> str:
    return (
        f"Envoi de {safe_name(branch)} refusé : la PR #{number} n'a pas pu être lue "
        "sur GitHub (gh), pour vérifier la suite de son ouverture. Vérifie la "
        "connexion de gh (gh auth status) et relance ; sinon, préviens "
        "l'utilisateur."
    )
