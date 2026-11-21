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
from pathlib import Path
from typing import Any

# L'identifiant de session sert de nom au fichier d'état : il est vérifié pour
# qu'il ne puisse pas désigner un fichier hors du dossier d'état (« ../x »).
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
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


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


def git_process(
    directory: Path,
    *args: str,
    timeout: float = 5,
) -> subprocess.CompletedProcess[str] | None:
    """Lance une commande Git dans le dossier ; None sans Git ni dossier.

    `subprocess.TimeoutExpired` est laissé à l'appelant : chaque hook décide
    s'il se tait ou s'il avertit.
    """
    git = find_program("git")
    if git is None or not directory.is_dir():
        return None
    # Programme trouvé par find_program, arguments fixés par les scripts, sans
    # shell : le dossier reçu de Claude Code n'est qu'un argument (règle ruff
    # S603 levée).
    return subprocess.run(  # noqa: S603
        [git, "-C", str(directory), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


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
