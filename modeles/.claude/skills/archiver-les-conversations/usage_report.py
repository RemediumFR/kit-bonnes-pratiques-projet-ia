"""Affichage des comptages de jetons : par membre et par mois, et par branche.

Lit les fichiers de tous les membres (`docs/consommation-ia/<prénom>.csv`) et
n'écrit rien. Par branche, donc par PR : GitHub dit quelles branches ont une PR ;
les autres sont regroupées « hors PR », avec leur détail.

Lancé par count_tokens.py (`--summary`, `--by-branch`).
Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from stack_check import StackCheckError, pull_request_branches
from usage_files import (
    OUTSIDE_REPOSITORY,
    TOKEN_COLUMNS,
    member_files,
    read_usage,
    tokens_of,
)

# Regroupements de l'affichage par branche. Le fichier garde le nom brut de la
# branche : la règle de regroupement peut changer sans perte d'information.
UNKNOWN_BRANCH = "(branche inconnue)"
# Toute branche sans PR d'après GitHub ; le détail suit la ligne.
OUTSIDE_PR = "(hors PR)"
# Les copies de travail de Claude Code ont une branche `claude/...` : aucune PR
# n'en part (constaté). Les renommer au début (SKILL.md, section 5).
# Sans réponse de GitHub, seules ces branches et `HEAD` sont rangées « hors PR ».
WORKTREE_BRANCH_PREFIX = "claude/"
NO_GITHUB = (
    "Attention : GitHub n'a pas répondu, les branches sans PR ne sont pas "
    "distinguées. Sous « hors PR » : seulement HEAD, les copies de travail "
    "claude/... et les dossiers hors dépôt ; une autre branche garde son nom, "
    "avec ou sans PR. {detail}"
)


def summarize(directory: Path) -> list[str]:
    """Totaux par membre et par mois, à partir des fichiers de tous les membres."""
    lines = []
    grand_total = Decimal(0)
    for path in member_files(directory):
        months: dict[str, dict[str, Decimal]] = defaultdict(
            lambda: defaultdict(Decimal)
        )
        for row in read_usage(path):
            month = months[row["jour"][:7]]
            for column in ("requetes", *TOKEN_COLUMNS, "cout_usd"):
                month[column] += Decimal(row[column])
        lines.append(f"{path.stem} :")
        for name, month in sorted(months.items()):
            tokens = " ; ".join(
                f"{column.removeprefix('jetons_')} {int(month[column]):,}"
                for column in TOKEN_COLUMNS
            )
            lines.append(
                f"  {name} : {int(month['requetes']):,} requêtes ; {tokens} ; "
                f"{month['cout_usd']:.2f} $"
            )
            grand_total += month["cout_usd"]
    lines.append(f"Coût hypothétique total, tous membres : {grand_total:.2f} $")
    return lines


def branch_label(branch: str, with_pull_request: frozenset[str] | None) -> str:
    """Ligne où une branche est comptée à l'affichage.

    `with_pull_request` : branches qui ont, ou ont eu, une PR d'après GitHub ;
    toute autre branche est « hors PR ». None : GitHub n'a pas répondu ; seules
    les branches qui n'ont jamais de PR (`HEAD`, aucune branche ; copies de
    travail `claude/...` ; dossiers hors dépôt) sont alors « hors PR ».
    """
    if not branch:
        return UNKNOWN_BRANCH
    if with_pull_request is not None:
        return branch if branch in with_pull_request else OUTSIDE_PR
    if branch in ("HEAD", OUTSIDE_REPOSITORY) or branch.startswith(
        WORKTREE_BRANCH_PREFIX
    ):
        return OUTSIDE_PR
    return branch


Totals = dict[str, dict[str, Decimal]]


def _by_cost(totals: Totals) -> list[tuple[str, dict[str, Decimal]]]:
    """Totaux du plus coûteux au moins coûteux."""
    return sorted(totals.items(), key=lambda t: (-t[1]["cout_usd"], t[0]))


def _total_line(indent: str, name: str, total: dict[str, Decimal]) -> str:
    return (
        f"{indent}{name} : {int(total['requetes']):,} requêtes ; "
        f"{int(total['jetons']):,} jetons ; {total['cout_usd']:.2f} $"
    )


def by_branch(directory: Path, with_pull_request: frozenset[str] | None) -> list[str]:
    """Totaux par branche Git (donc par PR), tous membres confondus, du plus
    coûteux au moins coûteux, à partir des fichiers de tous les membres. Les
    branches sans PR sont regroupées « hors PR », leur détail sous cette ligne
    (`branch_label`)."""
    totals: Totals = defaultdict(lambda: defaultdict(Decimal))
    outside: Totals = defaultdict(lambda: defaultdict(Decimal))
    for path in member_files(directory):
        for row in read_usage(path):
            label = branch_label(row["branche"], with_pull_request)
            groups = [totals[label]]
            if label == OUTSIDE_PR:
                groups.append(outside[row["branche"]])
            for total in groups:
                total["requetes"] += Decimal(row["requetes"])
                total["jetons"] += tokens_of([row])
                total["cout_usd"] += Decimal(row["cout_usd"])
    lines = ["Par branche, tous membres :"]
    for name, total in _by_cost(totals):
        lines.append(_total_line("  ", name, total))
        if name == OUTSIDE_PR:
            lines.extend(_total_line("      ", *item) for item in _by_cost(outside))
    grand_total = sum((t["cout_usd"] for t in totals.values()), Decimal(0))
    lines.append(f"Coût hypothétique total, tous membres : {grand_total:.2f} $")
    return lines


def show_by_branch(directory: Path) -> list[str]:
    """Affichage de `--by-branch` : demande à GitHub les branches qui ont une
    PR ; sans réponse, le dit en première ligne et garde l'ancien regroupement
    (décision du projet d'origine)."""
    try:
        return by_branch(directory, pull_request_branches(directory))
    except StackCheckError as error:
        return [NO_GITHUB.format(detail=error), *by_branch(directory, None)]
