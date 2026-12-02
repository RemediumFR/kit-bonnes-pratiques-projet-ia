"""Paramètres du dépôt (`.claude/kit.toml`) lus par les scripts de ce skill. À l'essai.

Jumeau du lecteur des hooks (`.claude/hooks/hook_support.py`, « Paramètres du
dépôt »), que les scripts ne peuvent pas importer : un dépôt peut prendre ce
skill sans les hooks, et les scripts sont lancés par `python -I`. Les deux
lecteurs vérifient le fichier avec les mêmes règles, recopiées telles quelles
ci-dessous ; un test (tests/test_kit_values.py) vérifie qu'ils jugent de même
le fichier d'exemple et chaque cas de refus.

Les scripts ne lisent que trois valeurs : `kit.schema`, `projet.prefixe` (noms
propres au dépôt : liste des mots à masquer, liste des dossiers hors dépôt,
repère du comptage, pilote de fusion des archives) et `projet.dossiers_code`
(mesure des lectures). Sans fichier : les valeurs du kit, comme avant. Un
fichier invalide fait refuser le script (`KitValuesError`), qui n'écrit rien :
les hooks, eux, prennent alors les valeurs du kit, et les noms divergeraient.

La variable `KIT_TOML` désigne un autre fichier (tests).
Schéma : docs/outils.md, « Paramètres du dépôt (kit.toml) ».
"""

from __future__ import annotations

import datetime
import os
import re
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

KIT_TOML_VARIABLE = "KIT_TOML"
# Le fichier du dépôt : `.claude/kit.toml`, deux dossiers au-dessus de ce skill.
KIT_TOML_DEFAULT = Path(__file__).resolve().parents[2] / "kit.toml"
KIT_TOML_MAX_BYTES = 64 * 1024
BOM = "\ufeff"
BOM_ERROR = (
    "fichier enregistré avec une marque d'ordre (BOM) : l'enregistrer en UTF-8 sans BOM"
)
KIT_SCHEMA = 1

# Valeurs du kit, celles d'un dépôt sans kit.toml.
KIT_PREFIX = "projet"
KIT_CODE_FOLDERS = ("backend",)
KIT_SEMGREP_RULES = ("p/python", "p/django", "p/github-actions")

NOTHING_WRITTEN = "Rien n'a été écrit."

# --- Règles du fichier, recopiées de hook_support.py --------------------------------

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


def shown_text(text: str) -> str:
    """Texte du dépôt sûr à recopier : espaces et retours à la ligne ramenés à
    une espace, caractères non imprimables retirés, longueur bornée."""
    printable = "".join(char if char.isprintable() else " " for char in text)
    single = " ".join(printable.split())
    if len(single) <= MAX_SHOWN_TEXT:
        return single
    return single[:MAX_SHOWN_TEXT] + "…"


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


# --- Lecture ------------------------------------------------------------------------


class KitValuesError(RuntimeError):
    """kit.toml invalide : le script s'arrête sans rien écrire. Le message ne
    reprend que des textes rendus sûrs (`shown_text`)."""


@dataclass(frozen=True)
class KitValues:
    """Les valeurs que lisent les scripts. `found` : le fichier existe."""

    found: bool = False
    prefix: str = KIT_PREFIX
    code_folders: tuple[str, ...] = KIT_CODE_FOLDERS


def kit_toml_path(environ: Mapping[str, str] | None = None) -> Path:
    """Fichier lu : celui de `KIT_TOML` s'il est donné, sinon `.claude/kit.toml`."""
    value = (os.environ if environ is None else environ).get(KIT_TOML_VARIABLE, "")
    return Path(value) if value.strip() else KIT_TOML_DEFAULT


def _refused(errors: Sequence[str]) -> KitValuesError:
    listed = " ; ".join(errors)
    return KitValuesError(
        f".claude/kit.toml invalide : {listed}. Le corriger d'après ces erreurs. "
        f"{NOTHING_WRITTEN}"
    )


def parse_kit_values(raw: bytes) -> KitValues:
    """Valeurs d'un contenu de kit.toml ; `KitValuesError` s'il est invalide."""
    if len(raw) > KIT_TOML_MAX_BYTES:
        raise _refused([f"fichier de plus de {KIT_TOML_MAX_BYTES // 1024} Ko"])
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise _refused(["fichier illisible : pas en UTF-8"]) from None
    if text.startswith(BOM):
        # tomllib refuse la marque d'ordre en tête : dire la vraie cause.
        raise _refused([BOM_ERROR])
    if not text.strip():
        raise _refused(["fichier vide"])
    try:
        document = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise _refused([f"syntaxe TOML fausse : {shown_text(str(error))}"]) from None
    except RecursionError:
        # tomllib est récursif : des tableaux ou tables imbriqués par milliers
        # dépassent la pile (même refus que hook_support.py).
        raise _refused(["fichier trop imbriqué : illisible"]) from None
    except ValueError as error:
        # Entier de plus de 4 300 chiffres : limite de conversion de Python.
        raise _refused([f"valeur illisible : {shown_text(str(error))}"]) from None
    errors = _check_document(document)
    if errors:
        raise _refused(errors)
    project = document["projet"]
    return KitValues(
        found=True,
        prefix=project.get("prefixe", KIT_PREFIX),
        code_folders=tuple(project.get("dossiers_code", KIT_CODE_FOLDERS)),
    )


def load_kit_values(path: Path | None = None) -> KitValues:
    """Valeurs du dépôt : sans fichier, celles du kit ; fichier illisible ou
    invalide : `KitValuesError`."""
    target = kit_toml_path() if path is None else path
    try:
        with target.open("rb") as handle:
            raw = handle.read(KIT_TOML_MAX_BYTES + 1)
    except FileNotFoundError:
        return KitValues()
    except OSError as error:
        raise _refused([f"fichier illisible ({type(error).__name__})"]) from None
    return parse_kit_values(raw)


def kit_name(name: str, values: KitValues | None = None) -> str:
    """Nom du kit renommé avec le préfixe du dépôt : « projet-archives »
    devient « <prefixe>-archives ». Un autre nom est rendu tel quel. Même règle
    que hook_support.kit_name, pour que hooks et scripts nomment pareil."""
    prefix = (load_kit_values() if values is None else values).prefix
    if name.startswith(f"{KIT_PREFIX}-"):
        return prefix + name.removeprefix(KIT_PREFIX)
    return name
