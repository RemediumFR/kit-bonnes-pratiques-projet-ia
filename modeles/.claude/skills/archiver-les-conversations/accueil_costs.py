"""Coûts du dépôt d'accueil recopiés dans le comptage d'un dépôt. À l'essai.

Un membre qui prépare ou lance ses travaux depuis un dépôt d'accueil y chiffre
les conversations qui visent ce dépôt, et les dépose hors de tout dépôt, dans
~/.claude/accueil-couts/<dossier>.csv (<dossier> : le nom que Claude Code donne
au dossier de conversations de ce dépôt). Au comptage complet, count_tokens.py
lit ce fichier par `read_accueil_costs` : chaque ligne est vérifiée, puis
ajoutée sous la mention « (accueil) » à la place de la branche. Sans ce
fichier, rien ne change.

Module à part de count_tokens.py : il se retire d'un bloc si l'essai est
abandonné. Il n'importe pas count_tokens.py, qui l'importe (`Rate` n'y sert
qu'aux annotations).

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

import csv
import re
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING

from conversation_folders import claude_folder_name, worktree_roots
from merge_archives import NOTHING_WRITTEN
from usage_files import (
    COST_STEP,
    FROM_ACCUEIL,
    MILLION,
    PRICE_COLUMNS,
    RATES_FILE,
    SESSION_ID,
    SPEEDS,
    TOKEN_COLUMNS,
    TOKEN_TYPES,
    USAGE_COLUMNS,
    CountError,
    parse_day,
)

if TYPE_CHECKING:
    from count_tokens import Rate

# Coûts déposés par le dépôt d'accueil, hors de tout dépôt (voir l'en-tête).
ACCUEIL_COSTS_DIR = Path(".claude") / "accueil-couts"
# Un nom de modèle : lettres, chiffres et ponctuation d'un identifiant, jamais
# un texte ni un chemin.
MODEL_NAME = re.compile(r"[A-Za-z0-9._:\[\]-]{1,100}")
# Valeurs d'une ligne des coûts de l'accueil : seulement ce que la suite du
# comptage sait lire (chiffres ASCII, date AAAA-MM-JJ exacte, nombres bornés).
# `str.isdigit` accepte « ² », `date.fromisoformat` accepte « 20261201 » et
# `Decimal` accepte « 1E+99999 » : le résumé ou la recopie casseraient ensuite.
ACCUEIL_INTEGER = re.compile(r"[0-9]{1,15}")
ACCUEIL_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ACCUEIL_DECIMAL = re.compile(r"[0-9]{1,9}(?:\.[0-9]{1,12})?")
# Écart toléré entre le coût d'une ligne de l'accueil et le calcul jetons ×
# prix de la même ligne : un pas d'enregistrement. build_rows, que l'accueil
# reprend, arrondit au plus près, soit un demi-pas d'écart au plus ; un pas
# entier admet aussi un autre mode d'arrondi, jamais un autre prix ni d'autres
# jetons d'un ordre de grandeur visible (un millionième de dollar).
ACCUEIL_COST_TOLERANCE = COST_STEP


def accueil_costs_file(start: Path) -> Path:
    """Fichier des coûts de l'accueil pour le dépôt qui contient `start` : nommé
    d'après le dossier de conversations du dépôt principal."""
    roots = worktree_roots(start)
    if not roots:
        raise RuntimeError(f"{start} n'est pas dans un dépôt Git.")
    return Path.home() / ACCUEIL_COSTS_DIR / f"{claude_folder_name(roots[0])}.csv"


def _accueil_refusal(line: int, reason: str) -> CountError:
    """Refus d'un fichier de l'accueil : le numéro de ligne et la raison, jamais
    le contenu ni le chemin du fichier."""
    return CountError(f"Coûts de l'accueil, ligne {line} : {reason}. {NOTHING_WRITTEN}")


def _check_accueil_row(
    row: dict[str, str], line: int, rates: list[Rate], rates_file: Path
) -> None:
    if not SESSION_ID.fullmatch(row["session"]):
        raise _accueil_refusal(line, "identifiant de conversation douteux")
    if not MODEL_NAME.fullmatch(row["modele"]) or row["vitesse"] not in SPEEDS:
        raise _accueil_refusal(line, "modèle ou vitesse illisible")
    decimals = (*PRICE_COLUMNS, "cout_usd")
    if not ACCUEIL_DAY.fullmatch(row["jour"]) or not all(
        ACCUEIL_DECIMAL.fullmatch(row[column]) for column in decimals
    ):
        raise _accueil_refusal(line, "jour ou nombre illisible")
    try:
        parse_day(row["jour"], "")
    except CountError:
        raise _accueil_refusal(line, "jour ou nombre illisible") from None
    for column in ("palier_au_dela_de", "requetes", *TOKEN_COLUMNS):
        if not ACCUEIL_INTEGER.fullmatch(row[column]):
            raise _accueil_refusal(line, "nombre entier illisible")
    if not any(
        rate.model == row["modele"] and rate.speed == row["vitesse"] for rate in rates
    ):
        # L'accueil chiffre avec la table du kit : une table du dépôt plus
        # ancienne n'a pas encore un modèle récent.
        raise _accueil_refusal(
            line,
            "modèle absent de la table des tarifs du dépôt : mettre à jour "
            f"{rates_file} d'après celle du kit",
        )
    expected = (
        sum(
            (
                Decimal(row[f"jetons_{label}"]) * Decimal(row[f"prix_{label}"])
                for label in TOKEN_TYPES.values()
            ),
            Decimal(0),
        )
        / MILLION
    )
    if abs(Decimal(row["cout_usd"]) - expected) > ACCUEIL_COST_TOLERANCE:
        raise _accueil_refusal(line, "coût différent du calcul jetons × prix")


def read_accueil_costs(
    path: Path,
    rates: list[Rate],
    rates_file: Path = Path("docs") / "consommation-ia" / RATES_FILE,
) -> list[dict[str, str]]:
    """Lignes des coûts de l'accueil, vérifiées, sous la mention « (accueil) »
    à la place de la branche. Fichier absent : aucune ligne. Fichier mal formé,
    modèle absent de la table des tarifs (`rates`) ou coût qui ne suit pas ses
    jetons et ses prix : `CountError`, avant toute écriture."""
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader, None)
            if header != USAGE_COLUMNS:
                raise _accueil_refusal(1, "colonnes inattendues")
            rows: list[dict[str, str]] = []
            for line, values in enumerate(reader, start=2):
                if len(values) != len(USAGE_COLUMNS):
                    raise _accueil_refusal(line, "nombre de colonnes faux")
                row = dict(zip(USAGE_COLUMNS, values, strict=True))
                _check_accueil_row(row, line, rates, rates_file)
                rows.append({**row, "branche": FROM_ACCUEIL})
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        raise CountError(
            f"Coûts de l'accueil illisibles ({type(error).__name__}). {NOTHING_WRITTEN}"
        ) from None
    return rows
