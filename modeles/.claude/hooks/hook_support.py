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
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple

# Règles de kit.toml, communes aux hooks et aux scripts du skill d'archivage
# (kit_rules.py, voisin de ce module).
import kit_rules
from kit_rules import (
    KIT_CODE_FOLDERS,
    KIT_CONTEXT_TOKENS,
    KIT_COUNT_DAYS,
    KIT_PREFIX,
    KIT_SEMGREP_RULES,
    KIT_TOML_VARIABLE,
    RISK_PREFIX,
    read_document,
)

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


# --- Paramètres du dépôt (`.claude/kit.toml`, à l'essai) ---------------------------
#
# `.claude/kit.toml` dit ce qui vient du kit et les valeurs propres au dépôt :
# préfixe des noms (dossiers d'état, variables), dossiers du code, seuils,
# contrôles coupés avec leur risque. Sans ce fichier, les valeurs du kit
# s'appliquent, exactement comme avant. Un fichier invalide (syntaxe, clé
# inconnue, contrôle coupé sans risque…) est ignoré en entier : les valeurs du
# kit s'appliquent et aucun contrôle n'est coupé ; kit_status.py le dit au
# démarrage. Le même lecteur sert kit_status.py (affichage, `--check`, CI).
# Les règles du fichier sont dans kit_rules.py, voisin de ce module, dont le
# skill d'archivage a une copie identique. Schéma : docs/outils.md,
# « Paramètres du dépôt (kit.toml) ».
#
# Pas de `dataclasses` ici : ce module est importé à chaque fin de tour
# (turn_guard.py), où ce module coûte environ 150 ms (mesure, /simplify).

KIT_TOML_DEFAULT = Path(__file__).resolve().parents[1] / "kit.toml"
# Règles que d'autres modules lisent ici (kit_status.py, tests des hooks) :
# définies sous leur nom dans ce module, qui les exporte ainsi.
CONTROLS = kit_rules.CONTROLS
KIT_TOML_MAX_BYTES = kit_rules.KIT_TOML_MAX_BYTES
shown_text = kit_rules.shown_text


class KitSettings(NamedTuple):
    """Paramètres lus dans kit.toml, ou valeurs du kit.

    `found` : le fichier existe. `errors` : non vide, le fichier est invalide
    et toutes les valeurs sont celles du kit, sans contrôle coupé.
    `disabled` : contrôles coupés, avec le risque déclaré (texte du dépôt).
    """

    path: Path
    found: bool = False
    errors: tuple[str, ...] = ()
    project: str | None = None
    prefix: str = KIT_PREFIX
    code_folders: tuple[str, ...] = KIT_CODE_FOLDERS
    context_tokens: int = KIT_CONTEXT_TOKENS
    count_days: int = KIT_COUNT_DAYS
    semgrep_rules: tuple[str, ...] = KIT_SEMGREP_RULES
    disabled: tuple[tuple[str, str], ...] = ()


def kit_toml_path(environ: Mapping[str, str] | None = None) -> Path:
    """Fichier lu : celui de `KIT_TOML` s'il est donné, sinon `.claude/kit.toml`
    du dépôt, trouvé depuis l'emplacement de ce module."""
    value = (os.environ if environ is None else environ).get(KIT_TOML_VARIABLE, "")
    return Path(value) if value.strip() else KIT_TOML_DEFAULT


def parse_kit_settings(raw: bytes, path: Path) -> KitSettings:
    """Paramètres d'un contenu de kit.toml (fonction pure, éprouvée sur des
    textes fabriqués). Invalide : les valeurs du kit, avec les erreurs."""
    document, errors = read_document(raw)
    if document is None:
        return KitSettings(path, True, errors)
    project = document["projet"]
    thresholds = document.get("seuils", {})
    controls = document.get("controles", {})
    disabled = tuple(
        (name, controls[RISK_PREFIX + name])
        for name in CONTROLS
        if controls.get(name) is False
    )
    return KitSettings(
        path,
        found=True,
        project=project["nom"],
        prefix=project.get("prefixe", KIT_PREFIX),
        code_folders=tuple(project.get("dossiers_code", KIT_CODE_FOLDERS)),
        context_tokens=thresholds.get("contexte_jetons", KIT_CONTEXT_TOKENS),
        count_days=thresholds.get("comptage_jours", KIT_COUNT_DAYS),
        semgrep_rules=tuple(
            document.get("ci", {}).get("regles_semgrep", KIT_SEMGREP_RULES)
        ),
        disabled=disabled,
    )


def load_kit_settings(path: Path | None = None) -> KitSettings:
    """Paramètres du dépôt : absent, les valeurs du kit sans erreur ; illisible
    ou invalide, les valeurs du kit avec les erreurs."""
    target = kit_toml_path() if path is None else path
    try:
        with target.open("rb") as handle:
            raw = handle.read(KIT_TOML_MAX_BYTES + 1)
    except FileNotFoundError:
        return KitSettings(target)
    except OSError as error:
        return KitSettings(
            target, True, (f"fichier illisible ({type(error).__name__})",)
        )
    return parse_kit_settings(raw, target)


def kit_name(name: str, settings: KitSettings | None = None) -> str:
    """Nom du kit renommé avec le préfixe du dépôt : « projet-push-guard »
    devient « <prefixe>-push-guard », « PROJET_STOP_CHECKS » devient
    « <PREFIXE>_STOP_CHECKS ». Un autre nom est rendu tel quel."""
    prefix = (load_kit_settings() if settings is None else settings).prefix
    if name.startswith(f"{KIT_PREFIX}-"):
        return prefix + name.removeprefix(KIT_PREFIX)
    if name.startswith(f"{KIT_PREFIX.upper()}_"):
        variable = prefix.upper().replace("-", "_")
        return variable + name.removeprefix(KIT_PREFIX.upper())
    return name


def control_enabled(name: str, settings: KitSettings | None = None) -> bool:
    """Vrai sauf si le dépôt coupe ce contrôle dans un kit.toml valide (avec sa
    ligne de risque). Un nom hors de `CONTROLS` est une erreur de programmation."""
    if name not in CONTROLS:
        raise ValueError(f"contrôle inconnu : {name}")
    current = load_kit_settings() if settings is None else settings
    return all(disabled != name for disabled, _ in current.disabled)
