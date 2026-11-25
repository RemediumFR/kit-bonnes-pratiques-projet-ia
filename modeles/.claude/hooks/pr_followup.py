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
- archive et jetons : un commit fait sur la branche elle-même (`git log
  --first-parent --no-merges`), après le début de la suite, qui touche
  `docs/archives/conversations/` ou `docs/consommation-ia/`. Une PR du milieu
  de la pile archive à chaque publication, et les PR du dessus intègrent ces
  commits par une fusion : sans `--first-parent`, l'archive de la PR du
  dessous comptait pour celle du dessus ;
- `docs/bienvenue.md` : une ligne qui cite `#N`, ajoutée depuis le début de la
  suite, ou faisant partie des changements de la PR (comparaison avec sa
  branche de base, lue sur GitHub) : une ligne écrite avant l'ouverture compte
  aussi.

Les preuves sont cherchées dans le commit envoyé (`<sha>` de
`git push origin <sha>:refs/heads/<branche>`), pas dans la branche locale.

Une étape refusée par son contrôle (archive refusée par `stack_check.py` :
branche plus ancienne que le pilote de fusion des archives, ou pilote non
réglé sur le poste) ou remise à plus tard s'inscrit dans la description de la PR, visible de toute
l'équipe (règle), par une case qui commence par un marqueur fixe
(décision du projet d'origine, après la relecture structurelle : des
mots cherchés n'importe où dans la case laissaient passer « archive : en
attente de l'ouverture », écrit naturellement dans une réservation) :

- `- [ ] Reporté — <étape> : <raison>` (case non cochée, raison non vide) ;
- `- [ ] Sans objet — <étape>` (cochée ou non).

Une fois l'étape faite sur une autre PR, la case « Reporté » est remplacée par
une case cochée qui nomme cette PR (décision du projet d'origine :
une case « Reporté » cochée, que le skill demandait, faisait refuser l'envoi) :

- `- [x] Archivé — sur la PR #N` ;
- `- [x] Jetons — comptés sur la PR #N`.

Le garde-fou ne vérifie pas que la PR #N existe ni qu'elle porte l'archive :
comme pour « Reporté », la case est visible de toute l'équipe et relue.

La description est lue sur GitHub au moment de l'envoi. Une case qu'elle
cache au lecteur, dans un commentaire HTML ou un bloc de code, ne compte pas
(revue de sécurité). Les cases de la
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

Limites (docs/outils.md, « Suite de l'ouverture d'une PR ») : après une repose
(rebase) de la branche, les commits comparés au point de départ peuvent
compter un commit d'archive ou de jetons d'une PR du dessous (une mise à jour
par fusion, elle, ne compte plus depuis `--first-parent --no-merges`) ; un `gh pr edit` que le lecteur de
commandes ne sait pas lire n'est pas vu (l'envoi suivant le rattrape par
l'étiquette lue sur GitHub).
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from hook_support import (
    REMOTE,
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

# Ce que GitHub n'affiche pas comme une case (revue de sécurité) : un
# commentaire HTML, jusqu'à sa fin ou, s'il n'est pas fermé,
# jusqu'à la fin du texte ; un bloc de code, ouvert par trois accents graves
# ou tildes au moins et fermé par une ligne du même signe, au moins aussi
# longue, sans rien d'autre.
HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
CODE_FENCE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})")

# Marqueur fixe en tête de case : « Reporté — <étape> : <raison> » ou « Sans
# objet — <étape> ». Tiret long, demi-long ou simple, majuscule facultative.
DEFERRAL = re.compile(
    r"(?P<kind>reporté|sans objet)\s*[—–-]\s*(?P<steps>[^:]*?)\s*"
    r"(?::\s*(?P<reason>.*?))?\s*$",
    re.IGNORECASE,
)

# Étape faite sur une autre PR (décision du projet d'origine) : case
# cochée « Archivé — sur la PR #N » ou « Jetons — comptés sur la PR #N »,
# numéro obligatoire, complément libre après lui. Le skill demandait de cocher
# la case « Reporté » une fois l'étape faite, ce que le garde-fou refuse : des
# PR archivées sur une autre PR ne pouvaient plus être envoyées.
DONE_ELSEWHERE = {
    Step.ARCHIVE: re.compile(
        r"archivé\s*[—–-]\s*sur\s+la\s+PR\s+#[1-9][0-9]*", re.IGNORECASE
    ),
    Step.TOKENS: re.compile(
        r"jetons\s*[—–-]\s*comptés\s+sur\s+la\s+PR\s+#[1-9][0-9]*", re.IGNORECASE
    ),
}

HOW_TO_DEFER = (
    "Une étape refusée par son contrôle (archive refusée par stack_check.py) "
    "ou remise à plus tard s'inscrit dans la description de la PR, par une case "
    "« - [ ] Reporté — <étape> : <raison> » (une étape sans objet : "
    "« - [ ] Sans objet — <étape> ») ; préviens alors l'utilisateur. Une fois "
    "l'étape faite sur une autre PR, la case « Reporté » est remplacée par "
    "« - [x] Archivé — sur la PR #N » ou « - [x] Jetons — comptés sur la PR #N »."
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


def resolve_tip(directory: Path, revision: str) -> str | None:
    """Le commit désigné par `revision` (commit envoyé), ou None s'il est
    introuvable. Un nom qui commence par `-` serait lu par Git comme une
    option : il est refusé."""
    if revision.startswith("-"):
        return None
    return run_git(
        directory, "rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}"
    )


def _touched_folders(directory: Path, base: str, tip: str) -> set[str]:
    """Les dossiers de preuve (archive, jetons) touchés par un commit fait sur
    la branche après `base`, jusqu'au commit envoyé `tip` : un seul lancement
    de Git pour les deux."""
    names = run_git(
        directory,
        "log",
        # Les commits faits sur la branche elle-même : pas ceux qu'une fusion
        # de la PR du dessous y apporte, avec son archive, ni la
        # fusion elle-même, que `--first-parent` montrerait avec les fichiers
        # qu'elle apporte.
        "--first-parent",
        "--no-merges",
        "--format=",
        "--name-only",
        f"{base}..{tip}",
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


def _welcome_added(directory: Path, revisions: str, number: int) -> bool:
    """Une ligne ajoutée à docs/bienvenue.md entre les deux commits de
    `revisions` (`a..b` ou `a...b`) cite `#N`."""
    diff = run_git(directory, "diff", revisions, "--", WELCOME_FILE)
    if diff is None:
        return False
    cites = re.compile(rf"#{number}(?!\d)")
    return any(
        line.startswith("+") and not line.startswith("+++") and cites.search(line)
        for line in diff.splitlines()
    )


def _welcome_in_pr(
    directory: Path, view: dict[str, Any], tip: str, number: int
) -> bool:
    """La ligne qui cite `#N` fait partie des changements de la PR :
    comparaison du commit envoyé avec la copie locale de la branche de base
    de la PR (`origin/<base>`, à jour au dernier `git fetch`), depuis leur
    dernier commit commun (`a...b`), comme GitHub les montre.

    Rattrape une ligne écrite avant le début de la suite, dans le commit même
    de l'ouverture. Une ligne venue de la branche de
    base (PR du dessous) n'en fait pas partie. Base absente, illisible ou
    inconnue en local : False, l'envoi reste refusé comme avant.
    """
    base = view.get("baseRefName")
    # Un nom de branche Git ne commence jamais par `-` et ne contient jamais
    # `..` : un nom lu sur GitHub qui le ferait n'est pas utilisé.
    if not isinstance(base, str) or not base or base.startswith("-") or ".." in base:
        return False
    return _welcome_added(directory, f"refs/remotes/{REMOTE}/{base}...{tip}", number)


def missing_steps(
    directory: Path, branch: str, followup: FollowUp, tip: str
) -> list[Step]:
    """Les étapes de la suite complète sans preuve dans Git ni dans l'état,
    jugées sur le commit envoyé `tip`."""
    # Deux façons de lire les commits de la PR, voulues (relecture
    # structurelle). Une archive ou un comptage ne
    # dit pas à quelle PR il appartient : seul l'historique de la branche le
    # dit (`_touched_folders`, sans ce qu'une fusion apporte). La ligne de
    # `bienvenue.md` se reconnaît à son contenu (elle cite `#N`) : toute la
    # plage suffit, une ligne venue d'une autre PR cite un autre numéro. Une
    # plage unique demanderait la base lue sur GitHub à chaque envoi.
    touched = _touched_folders(directory, followup.base, tip)
    done = {
        Step.RENAME: _rename_done(branch, followup),
        Step.ARCHIVE: ARCHIVE_DIR in touched,
        Step.TOKENS: TOKENS_DIR in touched,
        Step.WELCOME: _welcome_added(
            directory, f"{followup.base}..{tip}", followup.number
        ),
    }
    return [step for step in Step if not done[step]]


def _shown_boxes(body: str) -> Iterator[re.Match[str]]:
    """Les cases de la description que GitHub affiche comme des cases : hors
    des commentaires HTML et des blocs de code. Une description qui recopiait
    les exemples du skill dans un bloc de code valait étape faite, sans
    qu'aucune case cochée ne soit visible (revue de sécurité)."""
    fence: str | None = None
    for line in HTML_COMMENT.sub("", body).splitlines():
        found = CODE_FENCE.match(line)
        if fence is not None:
            # Une ligne qui ferme le bloc ne porte rien d'autre : « ```python »
            # en ouvre un dans l'exemple, il ne ferme pas celui-ci.
            closes = (
                found is not None
                and found["fence"][0] == fence[0]
                and len(found["fence"]) >= len(fence)
                and line.strip() == found["fence"]
            )
            if closes:
                fence = None
            continue
        if found is not None:
            fence = found["fence"]
            continue
        box = CHECKBOX.match(line)
        if box is not None:
            yield box


def deferred_steps(body: str) -> set[Step]:
    """Les étapes reportées ou sans objet, d'après les cases de la description
    de la PR qui commencent par le marqueur fixe (`DEFERRAL`)."""
    deferred: set[Step] = set()
    for box in _shown_boxes(body):
        marker = DEFERRAL.match(box["text"])
        if marker is None:
            continue
        # Un report dit pourquoi : coché ou sans raison, il ne vaut pas
        # report. Une fois l'étape faite ailleurs, il est remplacé par une
        # case de `DONE_ELSEWHERE`.
        postponed = marker["kind"].lower() == "reporté"
        reason = (marker["reason"] or "").strip()
        if postponed and (box["mark"] != " " or not reason):
            continue
        steps = marker["steps"].lower()
        deferred |= {step for step, word in KEYWORDS.items() if word in steps}
    return deferred


def done_elsewhere_steps(body: str) -> set[Step]:
    """Les étapes faites sur une autre PR, d'après les cases cochées de la
    description qui commencent par un marqueur de `DONE_ELSEWHERE`."""
    done: set[Step] = set()
    for box in _shown_boxes(body):
        if box["mark"] == " ":
            continue
        done |= {
            step for step, marker in DONE_ELSEWHERE.items() if marker.match(box["text"])
        }
    return done


def excused_steps(body: str) -> set[Step]:
    """Les étapes que la description de la PR excuse : reportées ou sans objet
    (`deferred_steps`), ou faites sur une autre PR (`done_elsewhere_steps`)."""
    return deferred_steps(body) | done_elsewhere_steps(body)


def pr_view(directory: Path, number: int) -> dict[str, Any] | None:
    """Étiquettes, description et branche de base de la PR lues sur GitHub ;
    None si `gh` n'a pas répondu. Remplacée dans les tests."""
    try:
        result = run_program(
            "gh",
            ["pr", "view", str(number), "--json", "labels,body,baseRefName"],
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


def check_followup(
    path: Path, branch: str, directory: Path | None, source: str | None = None
) -> Verdict:
    """Contrôle de l'envoi de la branche : refusé si la suite de sa PR n'est
    pas finie ; `finished` si elle l'est (étapes faites ou reportées dans la
    description). Ne fait que lire : l'état n'est écrit qu'après la décision.

    `source` : le commit envoyé, tel qu'écrit dans la commande (`<sha>` de
    `git push origin <sha>:refs/heads/<branche>`) ; None : la branche locale
    du même nom. Les preuves sont cherchées dans ce commit (un envoi depuis un
    commit détaché était jugé sur l'ancienne pointe de la branche).
    """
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
    sent = source if source is not None else f"refs/heads/{branch}"
    tip = resolve_tip(directory, sent)
    if tip is None:
        return Verdict(
            f"Envoi de {safe_name(branch)} refusé : le commit envoyé "
            f"({safe_name(sent)}) est introuvable dans la copie de travail, la "
            f"suite de la PR #{number} ne peut pas être vérifiée. Vérifie le "
            "nom du commit, ou lance l'envoi depuis la copie de travail de la "
            "branche."
        )
    missing = missing_steps(directory, branch, followup, tip)
    if missing:
        if view is None:
            view = pr_view(directory, number)
        if view is None:
            return Verdict(_unreadable(branch, number))
        body = view.get("body")
        excused = excused_steps(body) if isinstance(body, str) else set()
        # Comparaison avec la base lancée seulement si la ligne manque encore.
        welcome_pending = Step.WELCOME in missing and Step.WELCOME not in excused
        if welcome_pending and _welcome_in_pr(directory, view, tip, number):
            excused.add(Step.WELCOME)
        missing = [step for step in missing if step not in excused]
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
