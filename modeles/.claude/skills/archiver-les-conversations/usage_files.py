"""Fichiers du comptage des jetons : leur format, leur lecture et leur écriture.

`docs/consommation-ia/` contient un fichier par membre (`<prénom>.csv`, une ligne
par conversation, branche Git, jour, modèle, vitesse et palier de prix) et la
table des tarifs (`tarifs.csv`). Ce module en fixe les colonnes, vérifie chaque
ligne dès la lecture et écrit un fichier d'un coup. Les colonnes propres à la
table des tarifs restent dans count_tokens.py, avec sa lecture.

Il sert à count_tokens.py, qui compte et écrit, et à usage_report.py, qui
affiche les totaux. Il n'importe ni l'un ni l'autre ; count_tokens.py importe
usage_report.py pour lancer ses affichages, jamais l'inverse.

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

import csv
from collections.abc import Iterable
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

# Types de jetons, dans l'ordre des colonnes, et leur nom dans les fichiers CSV.
TOKEN_TYPES: dict[str, str] = {
    "input": "entree",
    "cache_write_5m": "ecriture_cache_5min",
    "cache_write_1h": "ecriture_cache_1h",
    "cache_read": "lecture_cache",
    "output": "sortie",
}
PRICE_COLUMNS = [f"prix_{label}" for label in TOKEN_TYPES.values()]
TOKEN_COLUMNS = [f"jetons_{label}" for label in TOKEN_TYPES.values()]

RATES_FILE = "tarifs.csv"

USAGE_COLUMNS = [
    "session",
    "branche",
    "jour",
    "modele",
    "vitesse",
    "palier_au_dela_de",
    "requetes",
    *TOKEN_COLUMNS,
    *PRICE_COLUMNS,
    "cout_usd",
]
# Format d'avant, sans la branche : encore lu, réécrit au format
# actuel au comptage suivant. Ses lignes ont une branche vide (inconnue).
LEGACY_USAGE_COLUMNS = [c for c in USAGE_COLUMNS if c != "branche"]

# Écrit à la place de la branche pour les requêtes des dossiers hors dépôt (liste
# personnelle du membre, count_tokens.py) : le nom d'une branche d'un autre projet
# n'a pas à entrer dans le dépôt. Les espaces et les parenthèses garantissent
# qu'aucune branche Git ne porte ce nom.
OUTSIDE_REPOSITORY = "(hors dépôt)"


class CountError(Exception):
    """Erreur à afficher telle quelle : le comptage s'arrête sans rien écrire."""


def read_csv(
    path: Path, columns: list[str], legacy: list[str] | None = None
) -> list[dict[str, str]]:
    """Lit un fichier CSV dont les colonnes doivent être exactement `columns`.

    `legacy` : ancien jeu de colonnes encore accepté ; les colonnes qui lui
    manquent reçoivent une valeur vide.
    """
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != columns and (
            legacy is None or reader.fieldnames != legacy
        ):
            raise CountError(
                f"{path} : colonnes inattendues {reader.fieldnames}, "
                f"attendu {columns}. Fichier laissé tel quel."
            )
        rows = list(reader)
    for line, row in enumerate(rows, start=2):
        # Une ligne trop courte donne des valeurs None, une trop longue une clé
        # None : csv ne le signale pas lui-même.
        if None in row or None in row.values():
            raise CountError(f"{path.name}, ligne {line} : nombre de colonnes faux.")
        for column in columns:
            row.setdefault(column, "")
    return rows


def parse_decimal(value: str, where: str) -> Decimal:
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise CountError(f"{where} : « {value} » n'est pas un nombre.") from error
    if not number.is_finite() or number < 0:
        raise CountError(f"{where} : « {value} » doit être un nombre positif ou nul.")
    return number


def parse_day(value: str, where: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise CountError(
            f"{where} : date « {value} » invalide (AAAA-MM-JJ)."
        ) from error


def read_usage(path: Path) -> list[dict[str, str]]:
    """Lit le fichier d'un membre et vérifie chaque ligne dès la lecture : la
    suite (fusion, tri, totaux) peut alors se fier aux valeurs. Un fichier à
    l'ancien format (sans la branche) est accepté : branche vide."""
    rows = read_csv(path, USAGE_COLUMNS, legacy=LEGACY_USAGE_COLUMNS)
    for line, row in enumerate(rows, start=2):
        where = f"{path.name}, ligne {line}"
        if not (row["session"] and row["modele"] and row["vitesse"]):
            raise CountError(f"{where} : session, modèle et vitesse obligatoires.")
        parse_day(row["jour"], where)
        for column in ("palier_au_dela_de", "requetes", *TOKEN_COLUMNS):
            if not row[column].isdigit():
                raise CountError(f"{where} : « {row[column]} » n'est pas un entier.")
        for column in (*PRICE_COLUMNS, "cout_usd"):
            parse_decimal(row[column], where)
    return rows


def tokens_of(rows: Iterable[dict[str, str]]) -> int:
    """Total des jetons de lignes déjà vérifiées."""
    return sum(int(row[column]) for row in rows for column in TOKEN_COLUMNS)


def write_rows(path: Path, rows: list[dict[str, str]]) -> None:
    """Écrit le fichier d'un coup : un fichier à moitié écrit n'est jamais laissé."""
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=USAGE_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def member_files(directory: Path) -> list[Path]:
    """Fichiers de comptage de tous les membres (tout sauf la table des tarifs)."""
    files = sorted(p for p in directory.glob("*.csv") if p.name != RATES_FILE)
    if not files:
        raise CountError(f"Aucun fichier de membre dans {directory}.")
    return files
