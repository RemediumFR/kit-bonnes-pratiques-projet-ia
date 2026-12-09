"""Paramètres du dépôt (`.claude/kit.toml`) lus par les scripts de ce skill. À l'essai.

Second lecteur du fichier, à côté de celui des hooks (`.claude/hooks/hook_support.py`,
« Paramètres du dépôt »), que les scripts ne peuvent pas importer : un dépôt peut
prendre ce skill sans les hooks, et les scripts sont lancés par `python -I`. Les
règles du fichier sont dans `kit_rules.py`, voisin de ce module, copie identique
de celui des hooks ; un test (tests/test_kit_values.py) vérifie que les deux
copies sont identiques, octet pour octet, et que les deux lecteurs jugent de
même le fichier d'exemple et chaque cas de refus.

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

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import kit_rules
from kit_rules import KIT_PREFIX, KIT_TOML_VARIABLE, read_document

# Le fichier du dépôt : `.claude/kit.toml`, deux dossiers au-dessus de ce skill.
KIT_TOML_DEFAULT = Path(__file__).resolve().parents[2] / "kit.toml"
# Règles que d'autres modules lisent ici (measure_reads.py, tests) : définies
# sous leur nom dans ce module, qui les exporte ainsi.
KIT_CODE_FOLDERS = kit_rules.KIT_CODE_FOLDERS
KIT_TOML_MAX_BYTES = kit_rules.KIT_TOML_MAX_BYTES

NOTHING_WRITTEN = "Rien n'a été écrit."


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
    document, errors = read_document(raw)
    if document is None:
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
