"""Outils communs aux hooks de Claude Code du dépôt (`.claude/hooks/`).

Partagés par conversation_guard.py et push_guard.py, qui en avaient chacun leur
copie (relecture structurelle) : les deux
copies du nettoyage des noms avaient déjà divergé. Une seule règle désormais.
stack_guard.py s'en sert aussi (lancement de Git, sortie pour Claude Code).

Les hooks sont lancés avec `python -I`, qui n'ajoute pas le dossier du script au
chemin d'import : chaque script l'y ajoute lui-même avant d'importer ce module.
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

# L'identifiant de session sert de nom au fichier d'état (et celui d'un appel
# d'outil, de nom au marqueur de `claim_call`) : il est vérifié pour qu'il ne
# puisse pas désigner un fichier hors du dossier d'état (« ../x »).
SESSION_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")

# Un nom (branche, refspec, option) est recopié dans un message destiné à
# Claude : longueur bornée, et seuls les caractères d'un nom ordinaire sont
# gardés. Git permet les espaces Unicode : un nom de branche pourrait sinon
# porter une phrase, lue par Claude comme une consigne (revue de
# sécurité). `:` est gardé : il sépare les deux branches d'un refspec.
MAX_NAME_LENGTH = 100
UNSAFE_CHARACTERS = re.compile(r"[^A-Za-z0-9._/:-]")


def safe_name(name: str) -> str:
    """Nom sûr à recopier pour Claude : caractères ordinaires, longueur bornée."""
    safe = UNSAFE_CHARACTERS.sub("?", name)
    return safe if len(safe) <= MAX_NAME_LENGTH else safe[:MAX_NAME_LENGTH] + "…"


def state_path(state_dir: Path, session_id: object) -> Path | None:
    """Fichier d'état de la conversation ; None si l'identifiant est douteux."""
    if isinstance(session_id, str) and SESSION_ID.fullmatch(session_id):
        return state_dir / f"{session_id}.json"
    return None


def user_state_dir(name: str) -> Path:
    """Dossier d'état d'un hook, hors du dépôt, propre à l'utilisateur.

    Pas le dossier temporaire : sous Linux, `/tmp` est commun à tous les comptes,
    qui pourraient y créer ce dossier d'avance et piéger l'état (revue de
    sécurité).
    """
    return Path.home() / ".cache" / name


def read_state(path: Path) -> dict[str, Any] | None:
    """État relu (objet JSON) ; absent ou illisible : None. Chaque hook vérifie
    ensuite ses propres champs."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return raw if isinstance(raw, dict) else None


# Sous Windows, remplacer un fichier qu'un autre processus a ouvert au même
# instant échoue (PermissionError) : deux lancements du garde-fou sur la même
# commande écrivaient le même état ensemble, et le garde-fou refusait la
# commande (docs/journal-des-problemes.md). Cause réglée par
# `claim_call` ; ces tentatives restent en filet (lecture par un
# autre hook, antivirus). Quelques nouvelles
# tentatives, environ 1 s en tout, bien en deçà du délai du hook (30 s) ; au-delà,
# l'erreur remonte et le garde-fou refuse comme avant.
_REPLACE_ATTEMPTS = 10
_REPLACE_PAUSE_SECONDS = 0.02


def _replace_retrying(source: str, target: Path) -> None:
    """os.replace, retenté un court instant si le fichier est occupé."""
    for attempt in range(1, _REPLACE_ATTEMPTS):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            time.sleep(_REPLACE_PAUSE_SECONDS * attempt)
    # Dernière tentative : une erreur remonte, et le garde-fou refuse.
    os.replace(source, target)


def write_state(path: Path, data: dict[str, Any]) -> None:
    """Écrit l'état en une fois (fichier temporaire puis remplacement).

    Le fichier temporaire a un nom imprévisible, créé par `mkstemp` (jamais un
    fichier existant, lecture réservée à l'utilisateur) : un fichier ou un lien
    posé d'avance sous un nom deviné n'est jamais écrit (revue de sécurité).
    """
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.stem}-", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data))
        _replace_retrying(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


# Un même appel d'outil peut lancer un hook plusieurs fois : Claude Code lance
# chaque entrée de .claude/settings.json dont le filtre `if` vise la commande, et
# un filtre `if` n'admet qu'un motif. `gh pr edit 1 --remove-label en-preparation`
# correspond à ` pr ` et à `reparation` : deux lancements écrivaient le même état
# au même instant (PermissionError sous Windows, docs/journal-des-problemes.md).
# Un seul filtre écrit en bash (`case`) coûterait 0,3 à 0,5 s à
# chaque commande, même sans envoi (mesure) : les filtres restent,
# et seul le premier lancement d'un appel travaille.
CALL_MARKER_MAX_AGE_SECONDS = 3600


def _forget_old_calls(directory: Path) -> None:
    """Efface les marqueurs de plus d'une heure (un appel dure bien moins)."""
    limit = time.time() - CALL_MARKER_MAX_AGE_SECONDS
    for marker in directory.iterdir():
        try:
            if marker.stat().st_mtime < limit:
                marker.unlink()
        except OSError:
            # Effacé au même instant par un autre lancement, ou occupé : il le
            # sera au prochain passage.
            continue


def claim_call(directory: Path, hook: str, payload: dict[str, Any]) -> bool:
    """Vrai si ce lancement est le premier du hook `hook` pour cet appel d'outil.

    Le marqueur `<hook>-<tool_use_id>` est créé en mode « création seulement »
    (`O_EXCL`) : une seule création réussit, même au même instant, et rien n'est
    jamais remplacé. Un lancement qui trouve le marqueur s'arrête sans rien
    écrire ni décider : la décision du premier vaut pour l'appel (un refus
    l'emporte toujours chez Claude Code, et un premier lancement en panne
    bloque la commande). Sans identifiant sûr (absent, ou qui pourrait désigner
    un fichier hors du dossier), chaque lancement travaille, comme avant.
    """
    call_id = payload.get("tool_use_id")
    if not isinstance(call_id, str) or not SESSION_ID.fullmatch(call_id):
        return True
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    _forget_old_calls(directory)
    try:
        descriptor = os.open(
            directory / f"{hook}-{call_id}", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
        )
    except FileExistsError:
        return False
    os.close(descriptor)
    return True


# Dépôt GitHub de l'équipe, tel que nommé dans chaque copie de travail.
REMOTE = "origin"


# Sans terminal, Git ou le gestionnaire d'identifiants de Windows attendraient
# une saisie qui ne viendra jamais : ils échouent tout de suite à la place.
NO_PROMPT = {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}


def harden_environment() -> None:
    """Règle l'environnement du hook, hérité par les programmes qu'il lance.

    - Sous Windows, sans `NoDefaultCurrentDirectoryInExePath`, un programme
      est cherché dans le dossier courant avant le PATH : un `git.bat` posé
      là serait lancé (revue de sécurité de conversation_guard.py). Toute valeur suffit.
    - Aucune demande de mot de passe (`NO_PROMPT`).
    """
    if sys.platform == "win32":
        os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
    os.environ.update(NO_PROMPT)


def find_program(name: str) -> str | None:
    """Chemin d'un programme du PATH (Git, gh), jamais pris dans le dossier
    courant (environnement réglé d'abord, quel que soit le hook appelant)."""
    harden_environment()
    return shutil.which(name)


def run_program(
    name: str,
    args: Sequence[str],
    *,
    cwd: Path | None = None,
    timeout: float = 5,
) -> subprocess.CompletedProcess[str] | None:
    """Lance un programme du PATH (Git, gh) ; None s'il est introuvable.

    `subprocess.TimeoutExpired` est laissé à l'appelant : chaque hook décide
    s'il se tait, s'il avertit ou s'il refuse.
    """
    program = find_program(name)
    if program is None:
        return None
    # Programme trouvé par find_program, arguments fixés par les scripts, sans
    # shell : un dossier ou un numéro reçus ne sont que des arguments (règle
    # ruff S603 levée).
    return subprocess.run(  # noqa: S603
        [program, *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def git_process(
    directory: Path,
    *args: str,
    timeout: float = 5,
) -> subprocess.CompletedProcess[str] | None:
    """Lance une commande Git dans le dossier ; None sans Git ni dossier.

    `subprocess.TimeoutExpired` est laissé à l'appelant (run_program).
    """
    if not directory.is_dir():
        return None
    return run_program("git", ["-C", str(directory), *args], timeout=timeout)


def run_git(directory: Path, *args: str, timeout: float = 5) -> str | None:
    """Sortie d'une commande Git en lecture seule, ou None si elle échoue."""
    result = git_process(directory, *args, timeout=timeout)
    if result is None:
        return None
    output = result.stdout.strip()
    return output if result.returncode == 0 and output else None


def current_branch(directory: Path, timeout: float = 5) -> str | None:
    """Branche active du dossier ; None hors d'une branche."""
    return run_git(
        directory, "symbolic-ref", "--quiet", "--short", "HEAD", timeout=timeout
    )


def repository_root(directory: Path) -> Path | None:
    """Racine du dépôt Git qui contient le dossier ; None hors d'un dépôt."""
    root = run_git(directory, "rev-parse", "--show-toplevel")
    return Path(root) if root else None


def prompt_output(
    human: str, model: str, event: str = "UserPromptSubmit"
) -> dict[str, Any]:
    """Sortie d'un hook UserPromptSubmit (ou SessionStart, `event`) : un message
    affiché à l'humain (systemMessage) et un contexte ajouté pour Claude."""
    return {
        "systemMessage": human,
        "hookSpecificOutput": {
            "hookEventName": event,
            "additionalContext": model,
        },
    }


def use_utf8_streams() -> None:
    """Entrée et sortie en UTF-8 (JSON de Claude Code) : sous Windows, Python
    prendrait sinon la page de code de la console."""
    for stream in (sys.stdin, sys.stdout):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
