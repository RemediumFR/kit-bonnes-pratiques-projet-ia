"""Outils communs aux hooks de Claude Code du dépôt (`.claude/hooks/`).

Partagés par conversation_guard.py et push_guard.py, qui en avaient chacun leur
copie (relecture structurelle) : les deux
copies du nettoyage des noms avaient déjà divergé. Une seule règle désormais.
stack_guard.py s'en sert aussi (lancement de Git, sortie pour Claude Code).

Les hooks sont lancés avec `python -I`, qui n'ajoute pas le dossier du script au
chemin d'import : chaque script l'y ajoute lui-même avant d'importer ce module.
"""

from __future__ import annotations

import datetime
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
from pathlib import Path, PurePosixPath
from typing import Any, NamedTuple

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
# Schéma : docs/outils.md, « Paramètres du dépôt (kit.toml) ».
#
# Pas de `dataclasses` ici : ce module est importé à chaque fin de tour
# (turn_guard.py), où ce module coûte environ 150 ms (mesure, /simplify).

# Variable qui désigne un autre fichier que `.claude/kit.toml` : les tests la
# règlent sur un chemin absent (conftest.py), pour éprouver toujours les valeurs
# du kit, même dans un dépôt qui a son kit.toml.
KIT_TOML_VARIABLE = "KIT_TOML"
KIT_TOML_DEFAULT = Path(__file__).resolve().parents[1] / "kit.toml"
KIT_TOML_MAX_BYTES = 64 * 1024
BOM = "\ufeff"
BOM_ERROR = (
    "fichier enregistré avec une marque d'ordre (BOM) : l'enregistrer en UTF-8 sans BOM"
)
KIT_SCHEMA = 1

# Valeurs du kit, celles d'un dépôt sans kit.toml.
KIT_PREFIX = "projet"
KIT_CODE_FOLDERS = ("backend",)
KIT_CONTEXT_TOKENS = 200_000
KIT_COUNT_DAYS = 7
KIT_SEMGREP_RULES = ("p/python", "p/django", "p/github-actions")

PREFIX_PATTERN = re.compile(r"[a-z][a-z0-9-]{0,30}")
COMMIT_PATTERN = re.compile(r"[0-9a-f]{40}")
NULL_COMMIT = "0" * 40
# Date au format des documents du kit (« Dernière mise à jour : JJ/MM/AAAA »),
# chiffres ASCII seulement ; la date elle-même est vérifiée (_is_import_date).
IMPORT_DATE_PATTERN = re.compile(r"[0-9]{2}/[0-9]{2}/[0-9]{4}")
SEMGREP_RULE_PATTERN = re.compile(r"p/[a-z0-9-]+")

# Contrôles qu'un dépôt peut couper, et ce que chacun fait une fois coupé
# (hook concerné). Les quatre derniers sont déclarés seulement : aucun outil ne
# les lit, kit_status.py les affiche. Le garde des envois (refus d'un envoi vers
# main, d'une fusion, d'une commande illisible) et kit_status.py lui-même ne se
# coupent pas : un garde de sécurité ne se coupe pas par un fichier du dépôt.
CONTROLS = (
    "verification_version",  # stack_guard.py : se tait
    "nouveautes_bienvenue",  # résumé de bienvenue.md au démarrage : pas donné
    "dossier_du_projet",  # project_guard.py : se tait
    "une_conversation_par_sujet",  # conversation_guard.py, branche et palier
    "rappel_comptage",  # conversation_guard.py, rappel du comptage des jetons
    "rappel_skill",  # skill_reminder.py : se tait
    "suite_pr",  # pr_followup_guard.py et refus du second envoi (push_guard.py)
    "mode_booste",  # phrases d'activation du mode boosté : sans effet
    "format_reponse",  # turn_guard.py, modèle de réponse
    "rapport_session",  # turn_guard.py, rapport d'une session lancée
    "pre_commit",
    "ci",
    "test_descriptions_des_skills",
    "test_depot_md",
)
RISK_PREFIX = "risque_"

# Rubriques d'information : clés libres, listes de textes, que rien ne lit.
INFORMATION_SECTIONS = ("modules", "outils", "documents", "squelettes")
KNOWN_SECTIONS = ("kit", "projet", "seuils", "ci", "controles", *INFORMATION_SECTIONS)

# Texte du dépôt recopié pour Claude (risque, nom) : une ligne, caractères
# imprimables, longueur bornée. Un texte sur plusieurs lignes ou avec des
# caractères de contrôle pourrait sinon se faire passer pour une consigne.
MAX_SHOWN_TEXT = 300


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


def shown_text(text: str) -> str:
    """Texte du dépôt sûr à recopier : espaces et retours à la ligne ramenés à
    une espace, caractères non imprimables retirés, longueur bornée."""
    printable = "".join(char if char.isprintable() else " " for char in text)
    single = " ".join(printable.split())
    if len(single) <= MAX_SHOWN_TEXT:
        return single
    return single[:MAX_SHOWN_TEXT] + "…"


def kit_toml_path(environ: Mapping[str, str] | None = None) -> Path:
    """Fichier lu : celui de `KIT_TOML` s'il est donné, sinon `.claude/kit.toml`
    du dépôt, trouvé depuis l'emplacement de ce module."""
    value = (os.environ if environ is None else environ).get(KIT_TOML_VARIABLE, "")
    return Path(value) if value.strip() else KIT_TOML_DEFAULT


def _is_text_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_count(value: object) -> bool:
    """Entier d'au moins 1 (TOML lit `true` comme un booléen, jamais un entier,
    mais bool est un int en Python : écarté ici)."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _unknown_keys(
    table: dict[str, Any], allowed: Sequence[str], where: str
) -> list[str]:
    return [
        f"[{where}] : clé inconnue « {shown_text(key)} »"
        for key in table
        if key not in allowed
    ]


def _check_kit(table: dict[str, Any]) -> list[str]:
    errors = _unknown_keys(
        table, ("schema", "commit", "date_import", "nom", "reference"), "kit"
    )
    schema = table.get("schema")
    if schema is None:
        errors.append("[kit] : « schema » manque (vaut 1)")
    elif type(schema) is not int or schema != KIT_SCHEMA:
        # `type(...) is int` : ni booléen (un int en Python), ni flottant
        # (`schema = 1.0` vaut 1 en Python mais n'est pas un entier TOML).
        errors.append(f"[kit] : « schema » : version inconnue (attendu : {KIT_SCHEMA})")
    commit = table.get("commit")
    if not isinstance(commit, str) or not COMMIT_PATTERN.fullmatch(commit):
        errors.append("[kit] : « commit » manque ou n'a pas 40 caractères hexadécimaux")
    elif commit == NULL_COMMIT:
        errors.append("[kit] : « commit » nul : noter le commit du kit importé")
    date = table.get("date_import")
    if date is None or (isinstance(date, str) and not date.strip()):
        errors.append("[kit] : « date_import » manque")
    elif not isinstance(date, str):
        # `date_import = 2026-12-02`, sans guillemets, est une date TOML : la
        # clé est là, mais n'est pas un texte.
        errors.append(
            "[kit] : « date_import » doit être un texte entre guillemets "
            '(« "JJ/MM/AAAA" »)'
        )
    elif not _is_import_date(date):
        errors.append("[kit] : « date_import » : une date réelle, au format JJ/MM/AAAA")
    for key in ("nom", "reference"):
        if key in table and not isinstance(table[key], str):
            errors.append(f"[kit] : « {key} » doit être un texte")
    return errors


def _is_import_date(value: str) -> bool:
    if not IMPORT_DATE_PATTERN.fullmatch(value):
        return False
    day, month, year = (int(part) for part in value.split("/"))
    try:
        datetime.date(year, month, day)
    except ValueError:
        return False
    return True


def _is_relative_folder(value: str) -> bool:
    """Chemin relatif au dépôt, sans « .. », sans espace au bord ni caractère
    de contrôle : un tel dossier serait validé, puis jamais retrouvé."""
    path = PurePosixPath(value.replace("\\", "/"))
    return (
        bool(value.strip())
        and value == value.strip()
        and value.isprintable()
        and not path.is_absolute()
        and ":" not in value
        and ".." not in path.parts
        and path.parts not in ((), (".",))
    )


def _check_project(table: dict[str, Any]) -> list[str]:
    allowed = ("nom", "prefixe", "dossiers_code", "type", "python", "dossiers_tests")
    errors = _unknown_keys(table, allowed, "projet")
    name = table.get("nom")
    if not isinstance(name, str) or not name.strip():
        errors.append("[projet] : « nom » manque")
    prefix = table.get("prefixe", KIT_PREFIX)
    if not isinstance(prefix, str) or not PREFIX_PATTERN.fullmatch(prefix):
        errors.append(
            "[projet] : « prefixe » refusé (minuscules, chiffres et tirets, "
            "31 caractères au plus, commence par une lettre)"
        )
    folders = table.get("dossiers_code", list(KIT_CODE_FOLDERS))
    if not _is_text_list(folders) or not folders:
        errors.append(
            "[projet] : « dossiers_code » doit être une liste de textes non vide"
        )
    elif not all(_is_relative_folder(folder) for folder in folders):
        errors.append(
            "[projet] : « dossiers_code » : chemins relatifs au dépôt, sans « .. », "
            "sans espace au bord ni caractère de contrôle"
        )
    for key in ("type", "python"):
        if key in table and not isinstance(table[key], str):
            errors.append(f"[projet] : « {key} » doit être un texte")
    if "dossiers_tests" in table and not _is_text_list(table["dossiers_tests"]):
        errors.append("[projet] : « dossiers_tests » doit être une liste de textes")
    return errors


def _check_thresholds(table: dict[str, Any]) -> list[str]:
    errors = _unknown_keys(table, ("contexte_jetons", "comptage_jours"), "seuils")
    for key in ("contexte_jetons", "comptage_jours"):
        if key in table and not _is_count(table[key]):
            errors.append(f"[seuils] : « {key} » doit être un entier d'au moins 1")
    return errors


def _check_ci(table: dict[str, Any]) -> list[str]:
    errors = _unknown_keys(table, ("regles_semgrep",), "ci")
    rules = table.get("regles_semgrep", list(KIT_SEMGREP_RULES))
    if not _is_text_list(rules) or not rules:
        errors.append(
            "[ci] : « regles_semgrep » doit être une liste de textes non vide"
        )
    elif not all(SEMGREP_RULE_PATTERN.fullmatch(rule) for rule in rules):
        errors.append("[ci] : « regles_semgrep » : chaque règle a la forme p/<nom>")
    return errors


def _check_controls(table: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key, value in table.items():
        if key.startswith(RISK_PREFIX):
            name = key.removeprefix(RISK_PREFIX)
            if name not in CONTROLS:
                errors.append(f"[controles] : « {shown_text(key)} » : contrôle inconnu")
            elif name not in table:
                errors.append(f"[controles] : « {key} » sans « {name} »")
            elif not isinstance(value, str):
                errors.append(f"[controles] : « {key} » doit être un texte")
        elif key not in CONTROLS:
            errors.append(f"[controles] : contrôle inconnu « {shown_text(key)} »")
        elif not isinstance(value, bool):
            errors.append(f"[controles] : « {key} » vaut true ou false")
        elif value is False:
            risk = table.get(RISK_PREFIX + key)
            if not isinstance(risk, str) or not shown_text(risk):
                errors.append(
                    f"[controles] : « {key} » est coupé sans ligne "
                    f"« {RISK_PREFIX}{key} » remplie : il reste actif"
                )
    return errors


def _check_information(name: str, table: dict[str, Any]) -> list[str]:
    return [
        f"[{name}] : « {shown_text(key)} » doit être une liste de textes"
        for key, value in table.items()
        if not _is_text_list(value)
    ]


def _check_document(document: dict[str, Any]) -> list[str]:
    """Erreurs du fichier relu, une par ligne ; vide s'il est valide."""
    errors = [
        f"rubrique inconnue « [{shown_text(name)}] »"
        for name in document
        if name not in KNOWN_SECTIONS
    ]
    checks = {
        "kit": _check_kit,
        "projet": _check_project,
        "seuils": _check_thresholds,
        "ci": _check_ci,
        "controles": _check_controls,
    }
    for name in KNOWN_SECTIONS:
        if name not in document:
            if name in ("kit", "projet"):
                errors.append(f"rubrique [{name}] manquante")
            continue
        table = document[name]
        if not isinstance(table, dict):
            errors.append(f"« {name} » doit être une rubrique [{name}]")
        elif name in checks:
            errors.extend(checks[name](table))
        else:
            errors.extend(_check_information(name, table))
    return errors


def parse_kit_settings(raw: bytes, path: Path) -> KitSettings:
    """Paramètres d'un contenu de kit.toml (fonction pure, éprouvée sur des
    textes fabriqués). Invalide : les valeurs du kit, avec les erreurs."""
    if len(raw) > KIT_TOML_MAX_BYTES:
        return KitSettings(
            path, True, (f"fichier de plus de {KIT_TOML_MAX_BYTES // 1024} Ko",)
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return KitSettings(path, True, ("fichier illisible : pas en UTF-8",))
    if text.startswith(BOM):
        # tomllib refuse la marque d'ordre en tête (« Invalid statement at
        # line 1, column 1 ») : dire la vraie cause, que voit seul l'éditeur.
        return KitSettings(path, True, (BOM_ERROR,))
    if not text.strip():
        return KitSettings(path, True, ("fichier vide",))
    # Import ici : seul un dépôt qui a un kit.toml en paie le chargement.
    import tomllib

    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        return KitSettings(
            path, True, (f"syntaxe TOML fausse : {shown_text(str(error))}",)
        )
    except RecursionError:
        # tomllib est récursif : des tableaux ou tables imbriqués par milliers
        # (64 Ko suffisent) dépassent la pile. Sans ce refus, l'erreur
        # remonterait dans chaque hook, qui se tairait ou refuserait tout.
        return KitSettings(path, True, ("fichier trop imbriqué : illisible",))
    except ValueError as error:
        # Entier de plus de 4 300 chiffres : limite de conversion de Python.
        return KitSettings(
            path, True, (f"valeur illisible : {shown_text(str(error))}",)
        )
    errors = _check_document(document)
    if errors:
        return KitSettings(path, True, tuple(errors))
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
