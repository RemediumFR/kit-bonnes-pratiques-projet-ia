"""Compte les jetons Claude Code utilisés pour ce dépôt, et leur coût au tarif de l'API.

Claude Code enregistre chaque conversation sur le poste
(~/.claude/projects/<dossier>/<session>.jsonl, et celles des sous-agents dans
<session>/subagents/). Chaque réponse du modèle y porte un bloc `usage` : jetons
d'entrée, d'écriture dans le cache (5 minutes ou 1 heure), de lecture du cache et
de sortie.

Ce script additionne ces jetons pour toutes les conversations de ce dépôt sur ce
poste (dossier principal et copies de travail), et les enregistre dans le fichier
du membre (docs/consommation-ia/<prénom>.csv) : une ligne par conversation, branche
Git, jour (UTC), modèle, vitesse et palier de prix, avec le prix de chaque type de
jeton en vigueur ce jour-là (docs/consommation-ia/tarifs.csv) et le coût qui en
découle. La branche est celle où la requête a eu lieu : une branche correspond à
une PR. Les dossiers de conversations que le membre a listés hors du dépôt
(~/.claude/projet-dossiers-de-conversations.txt) sont comptés aussi, sous la
mention « (hors dépôt) » à la place de la branche. Le préfixe `projet` de ces
noms est celui du dépôt (`projet.prefixe` de `.claude/kit.toml`, kit_values.py).

Coûts du dépôt d'accueil (à l'essai) : un membre qui prépare ou lance ses
travaux depuis un dépôt d'accueil y chiffre les conversations qui visent ce
dépôt, et les dépose hors de tout dépôt, dans
~/.claude/accueil-couts/<dossier>.csv (<dossier> : le nom que Claude Code donne
au dossier de conversations de ce dépôt). Au comptage complet, ces lignes sont
vérifiées puis ajoutées sous la mention « (accueil) » à la place de la branche.
Sans ce fichier, rien ne change.

Le coût est hypothétique : l'abonnement Claude Team est un forfait, il n'est pas
facturé au jeton. Aucun contenu de conversation n'est recopié, seulement des
nombres et des noms de branche.

Usage (depuis la racine du dépôt ou d'une copie de travail) :
    python .claude/skills/archiver-les-conversations/count_tokens.py --member Camille
    python .claude/skills/archiver-les-conversations/count_tokens.py --summary
    python .claude/skills/archiver-les-conversations/count_tokens.py --by-branch
    python .claude/skills/archiver-les-conversations/count_tokens.py --member Camille \
        --dir <dossier hors d'un dépôt d'équipe> --no-merge-driver

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from conversation_folders import (
    claude_folder_name,
    default_source_dirs,
    worktree_roots,
)
from kit_values import kit_name, load_kit_values
from merge_archives import check_archive_target, declared_driver
from redaction import load_masked_words
from stack_check import StackCheckError
from usage_files import (
    FROM_ACCUEIL,
    OUTSIDE_REPOSITORY,
    PRICE_COLUMNS,
    RATES_FILE,
    TOKEN_COLUMNS,
    TOKEN_TYPES,
    USAGE_COLUMNS,
    CountError,
    merge_usage,
    parse_day,
    parse_decimal,
    read_csv,
    read_usage,
    write_rows,
)
from usage_report import show_by_branch, summarize

RATE_COLUMNS = [
    "modele",
    "vitesse",
    "palier_au_dela_de",
    "valable_depuis",
    *PRICE_COLUMNS,
    "releve_le",
    "source",
]
SPEEDS = {"standard", "fast"}

# Dossiers de conversations hors du dépôt, que le membre fait compter en plus :
# sa liste personnelle, sur son poste et hors du dépôt, comme la liste des mots à
# masquer de l'export. Un dossier par ligne ; un nom sans chemin désigne un
# dossier de ~/.claude/projects. Nom du kit, renommé à l'usage avec le préfixe
# du dépôt (`.claude/kit.toml`).
PERSONAL_SOURCES_FILE_NAME = "projet-dossiers-de-conversations.txt"

# Repère du dernier comptage complet, hors du dépôt : le rappel du hook
# conversation_guard.py le lit (même emplacement dans `.claude/hooks/`, qui ne
# peut pas importer ce module ; un test de chaque côté fixe ce chemin). Le
# dossier prend le préfixe du dépôt (`count_marker`), comme dans le hook.
COUNT_MARKER = Path(".cache") / "projet-comptage-jetons" / "dernier-comptage.json"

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
# Fin des refus avant écriture (même phrase que merge_archives.py).
NOTHING_WRITTEN = "Rien n'a été écrit."

# Messages produits par Claude Code lui-même, sans appel au modèle (0 jeton).
IGNORED_MODELS = {"<synthetic>"}

MILLION = Decimal(1_000_000)
# Coût enregistré au millionième de dollar : les prix sont donnés par million de
# jetons, un arrondi au centime effacerait les petites conversations.
COST_STEP = Decimal("0.000001")
# Écart toléré entre le coût d'une ligne de l'accueil et le calcul jetons ×
# prix de la même ligne : un pas d'enregistrement. build_rows, que l'accueil
# reprend, arrondit au plus près, soit un demi-pas d'écart au plus ; un pas
# entier admet aussi un autre mode d'arrondi, jamais un autre prix ni d'autres
# jetons d'un ordre de grandeur visible (un millionième de dollar).
ACCUEIL_COST_TOLERANCE = COST_STEP

# Un prénom : des lettres, éventuellement séparées par une espace, une apostrophe
# ou un tiret (« Jean-Luc », « D'Arcy »). Rien qui puisse former un chemin.
MEMBER_NAME = re.compile(r"[^\W\d_]+(?:[ '’-][^\W\d_]+)*")

# Identifiant de conversation accepté pour un dossier hors dépôt : même forme que
# celle qu'accepte le hook (`.claude/hooks/hook_support.py`, SESSION_ID), qui ne
# peut pas être importé d'ici. Les identifiants de Claude Code (UUID) y entrent.
SESSION_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")


@dataclass(frozen=True)
class Rate:
    """Prix d'un modèle, en dollars par million de jetons, pour une période et
    un palier (taille de la requête au-delà de laquelle il s'applique)."""

    model: str
    speed: str
    threshold: int
    # date.min quand la colonne est vide : « depuis le début ».
    valid_from: date
    prices: Mapping[str, Decimal]
    # Prix tels qu'écrits dans tarifs.csv, recopiés à l'identique.
    raw_prices: Mapping[str, str]


@dataclass
class Request:
    """Une requête au modèle : où elle a été faite, quand, et ses jetons."""

    session: str
    # Branche Git au moment de la requête ; vide si Claude Code ne l'a pas notée.
    branch: str
    day: date
    model: str
    speed: str
    tokens: dict[str, int]
    # Cache écrit sans le détail 5 minutes / 1 heure : compté au tarif d'une heure.
    cache_split_assumed: bool = False


@dataclass
class ReadReport:
    """Ce que la lecture des conversations a constaté, pour l'afficher."""

    unreadable_lines: int = 0
    requests: list[Request] = field(default_factory=list)

    @property
    def assumed_one_hour(self) -> int:
        """Requêtes (une fois les doublons retirés) sans détail du cache."""
        return sum(r.cache_split_assumed for r in self.requests)


def member_file_name(member: str) -> str:
    """Nom du fichier d'un membre : son prénom en minuscules, sans accent."""
    name = member.strip()
    if not MEMBER_NAME.fullmatch(name):
        raise CountError(
            f"Prénom invalide : « {member} ». Lettres seulement, avec au besoin "
            "une espace, une apostrophe ou un tiret."
        )
    ascii_name = (
        unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    )
    slug = re.sub(r"[^a-z]+", "-", ascii_name.lower()).strip("-")
    if not slug or f"{slug}.csv" == RATES_FILE:
        raise CountError(f"Prénom inutilisable comme nom de fichier : « {member} ».")
    return f"{slug}.csv"


def load_rates(path: Path) -> list[Rate]:
    """Lit et vérifie la table des tarifs."""
    if not path.is_file():
        raise CountError(
            f"Table des tarifs introuvable : {path}. Lancer le script depuis la "
            "racine du dépôt, ou indiquer le dossier avec --dir."
        )
    rates: list[Rate] = []
    seen: set[tuple[str, str, int, date]] = set()
    for line, row in enumerate(read_csv(path, RATE_COLUMNS), start=2):
        where = f"{path.name}, ligne {line}"
        model, speed = row["modele"].strip(), row["vitesse"].strip()
        if not model or not row["source"].strip():
            raise CountError(f"{where} : modèle et source obligatoires.")
        if speed not in SPEEDS:
            raise CountError(
                f"{where} : vitesse « {speed} » inconnue {sorted(SPEEDS)}."
            )
        if not row["palier_au_dela_de"].isdigit():
            raise CountError(
                f"{where} : palier « {row['palier_au_dela_de']} » invalide."
            )
        threshold = int(row["palier_au_dela_de"])
        valid_from = (
            parse_day(row["valable_depuis"], where)
            if row["valable_depuis"]
            else date.min
        )
        parse_day(row["releve_le"], where)
        key = (model, speed, threshold, valid_from)
        if key in seen:
            raise CountError(f"{where} : tarif en double pour {model}.")
        seen.add(key)
        raw = {
            kind: row[f"prix_{label}"].strip() for kind, label in TOKEN_TYPES.items()
        }
        prices = {kind: parse_decimal(value, where) for kind, value in raw.items()}
        rates.append(Rate(model, speed, threshold, valid_from, prices, raw))
    if not rates:
        raise CountError(f"{path} : aucun tarif.")
    # Chaque période d'un modèle a un tarif de base (palier 0), valable pour
    # toutes les tailles de requête.
    for model, speed, _, valid_from in seen:
        if (model, speed, 0, valid_from) not in seen:
            since = "le début" if valid_from == date.min else valid_from
            raise CountError(
                f"{path.name} : {model} ({speed}, depuis {since}) "
                "n'a pas de tarif de base (palier 0)."
            )
    return rates


def find_rate(
    rates: Iterable[Rate], model: str, speed: str, day: date, prompt_tokens: int
) -> Rate:
    """Tarif en vigueur ce jour-là pour ce modèle, au palier de la requête."""
    candidates = [
        r
        for r in rates
        if r.model == model and r.speed == speed and r.valid_from <= day
    ]
    if not candidates:
        raise CountError(
            f"Aucun tarif pour le modèle {model} (vitesse {speed}) au {day} : "
            f"ajouter sa ligne dans {RATES_FILE}, d'après la page officielle des "
            "tarifs d'Anthropic."
        )
    latest = max(r.valid_from for r in candidates)
    period = [r for r in candidates if r.valid_from == latest]
    # Un palier s'applique aux requêtes plus grandes que lui (« au-delà de ») ;
    # le palier 0 s'applique à toutes.
    return max(
        (r for r in period if r.threshold == 0 or prompt_tokens > r.threshold),
        key=lambda r: r.threshold,
    )


def _count(container: Mapping[str, Any], key: str, where: str) -> int:
    value = container.get(key)
    if value is None:
        return 0
    # bool est un int en Python : on l'écarte explicitement.
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    raise CountError(f"{where} : « {key} » vaut {value!r}, nombre attendu.")


def _session_of(entry: Mapping[str, Any], path: Path, source: Path) -> str:
    """Conversation d'origine d'une requête.

    Une conversation copiée (« fork ») reprend les messages de l'originale avec
    leur `sessionId` d'origine ; un sous-agent porte celui de sa conversation.
    À défaut, on se fie à l'emplacement du fichier : `<session>.jsonl`, ou un
    fichier rangé sous le dossier `<session>/` (sous-agents).
    """
    session = entry.get("sessionId")
    if isinstance(session, str) and session:
        return session
    return path.relative_to(source).parts[0].removesuffix(".jsonl")


def _outside_session(entry: Mapping[str, Any], rank: int) -> str:
    """Session d'une requête d'un dossier hors dépôt (liste personnelle).

    Seul le `sessionId` noté par Claude Code est accepté, et seulement s'il a la
    forme d'un identifiant (même forme que les sessions lues par le hook,
    hook_support.SESSION_ID). Jamais de repli sur le nom d'un fichier ou d'un
    dossier : il viendrait d'un autre projet et partirait dans le fichier du
    membre, committé (revue de sécurité de la PR). Sinon, le
    comptage est refusé ; le message ne cite que le rang du dossier dans la
    liste, ni son chemin ni la valeur lue.
    """
    session = entry.get("sessionId")
    if isinstance(session, str) and SESSION_ID.fullmatch(session):
        return session
    raise CountError(
        f"Dossier n° {rank} de la liste personnelle des dossiers de conversations : "
        "une conversation n'a pas d'identifiant reconnaissable. Rien n'a été "
        "écrit. Retirer ce dossier de la liste personnelle, ou vérifier qu'il "
        "contient bien des conversations de Claude Code."
    )


def _branch_of(entry: Mapping[str, Any], where: str) -> str:
    """Branche Git où la requête a eu lieu, vide si elle n'est pas notée.

    Une conversation copiée garde la branche de chaque message d'origine
    (constaté dans le projet d'origine).
    """
    branch = entry.get("gitBranch")
    if branch is None:
        return ""
    if not isinstance(branch, str):
        raise CountError(
            f"{where} : branche Git illisible ; le format des conversations a "
            "peut-être changé."
        )
    return branch


def _request_from(
    entry: Mapping[str, Any], path: Path, source: Path, where: str
) -> Request | None:
    message = entry.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(message, dict) or not isinstance(usage, dict):
        return None
    model = message.get("model")
    if model in IGNORED_MODELS:
        return None
    if not isinstance(model, str) or not model:
        raise CountError(f"{where} : modèle absent d'une réponse.")
    try:
        moment = datetime.fromisoformat(str(entry.get("timestamp", "")))
    except ValueError as error:
        raise CountError(f"{where} : horodatage illisible.") from error
    if moment.tzinfo is None:
        raise CountError(f"{where} : horodatage sans fuseau horaire.")

    cache_total = _count(usage, "cache_creation_input_tokens", where)
    detail = usage.get("cache_creation")
    if isinstance(detail, dict):
        five = _count(detail, "ephemeral_5m_input_tokens", where)
        hour = _count(detail, "ephemeral_1h_input_tokens", where)
        if five + hour != cache_total:
            raise CountError(
                f"{where} : le détail du cache ne correspond pas à son total ; le "
                "format des conversations a peut-être changé."
            )
    else:
        # Sans détail, on retient le cache d'une heure, le plus cher : le coût
        # n'est jamais sous-estimé. Le nombre de cas est affiché.
        five, hour = 0, cache_total

    speed = usage.get("speed") or "standard"
    return Request(
        session=_session_of(entry, path, source),
        branch=_branch_of(entry, where),
        day=moment.astimezone(UTC).date(),
        model=model,
        speed=str(speed),
        tokens={
            "input": _count(usage, "input_tokens", where),
            "cache_write_5m": five,
            "cache_write_1h": hour,
            "cache_read": _count(usage, "cache_read_input_tokens", where),
            "output": _count(usage, "output_tokens", where),
        },
        cache_split_assumed=not isinstance(detail, dict) and cache_total > 0,
    )


def _entries(path: Path, report: ReadReport) -> Iterator[tuple[int, dict[str, Any]]]:
    """Lignes d'un fichier de conversation, avec leur numéro ; une ligne
    illisible est comptée dans le rapport puis ignorée."""
    with path.open(encoding="utf-8", errors="replace") as handle:
        for number, raw in enumerate(handle, start=1):
            try:
                entry = json.loads(raw)
            except json.JSONDecodeError:
                report.unreadable_lines += 1
                continue
            if isinstance(entry, dict):
                yield number, entry


def read_requests(
    files: list[tuple[Path, Path]], outside: Iterable[Path] = ()
) -> ReadReport:
    """Lit toutes les requêtes des conversations, chacune comptée une seule fois.

    `files` : couples (dossier de conversations, fichier), dans l'ordre de
    lecture. Une réponse peut être écrite plusieurs fois (diffusion en continu,
    ou copie d'une conversation) : l'identifiant du message et celui de la
    requête la désignent ; on garde sa dernière version, la plus complète.

    `outside` : dossiers hors du dépôt (liste personnelle). Leurs requêtes
    portent OUTSIDE_REPOSITORY à la place de leur branche, et leur session doit
    être un identifiant (`_outside_session`).
    """
    report = ReadReport()
    # Rang de chaque dossier hors dépôt dans la liste personnelle, pour les
    # messages : jamais son chemin ni son nom.
    outside_rank = {folder: rank for rank, folder in enumerate(outside, start=1)}
    unique: dict[tuple[str, ...], Request] = {}
    for source, path in files:
        for number, entry in _entries(path, report):
            where = f"{path}, ligne {number}"
            request = _request_from(entry, path, source, where)
            if request is None:
                continue
            if source in outside_rank:
                request.session = _outside_session(entry, outside_rank[source])
                request.branch = OUTSIDE_REPOSITORY
            message_id = entry["message"].get("id")
            key = (
                (str(message_id), str(entry.get("requestId")))
                if message_id
                else (str(path), str(number))
            )
            unique[key] = request
    report.requests = list(unique.values())
    if files and not report.requests:
        raise CountError(
            "Aucune utilisation de jetons trouvée dans les conversations : le format "
            "des fichiers de Claude Code a peut-être changé."
        )
    return report


RowKey = tuple[str, str, date, str, str, int]


def build_rows(requests: Iterable[Request], rates: list[Rate]) -> list[dict[str, str]]:
    """Regroupe les requêtes par conversation, branche, jour, modèle, vitesse et
    palier.

    Une même ligne a un seul tarif : le jour fixe la période, et le palier fait
    partie de la clé. Une conversation qui change de branche a une ligne par
    branche : son coût est réparti entre elles.
    """
    groups: dict[RowKey, tuple[Rate, list[Request]]] = {}
    for request in requests:
        prompt = sum(v for k, v in request.tokens.items() if k != "output")
        rate = find_rate(rates, request.model, request.speed, request.day, prompt)
        key = (
            request.session,
            request.branch,
            request.day,
            request.model,
            request.speed,
            rate.threshold,
        )
        groups.setdefault(key, (rate, []))[1].append(request)

    rows = []
    for key, (rate, members) in groups.items():
        session, branch, day, model, speed, threshold = key
        tokens: Counter[str] = Counter()
        for request in members:
            tokens.update(request.tokens)
        cost = (
            sum(
                (Decimal(tokens[kind]) * rate.prices[kind] for kind in TOKEN_TYPES),
                Decimal(0),
            )
            / MILLION
        )
        row = {
            "session": session,
            "branche": branch,
            "jour": day.isoformat(),
            "modele": model,
            "vitesse": speed,
            "palier_au_dela_de": str(threshold),
            "requetes": str(len(members)),
            "cout_usd": str(cost.quantize(COST_STEP, rounding=ROUND_HALF_UP)),
        }
        for kind, label in TOKEN_TYPES.items():
            row[f"jetons_{label}"] = str(tokens[kind])
            row[f"prix_{label}"] = rate.raw_prices[kind]
        rows.append(row)
    return rows


def personal_sources_file() -> Path:
    """Emplacement de la liste personnelle des dossiers de conversations hors
    dépôt, sur le poste du membre."""
    return Path.home() / ".claude" / kit_name(PERSONAL_SOURCES_FILE_NAME)


def count_marker() -> Path:
    """Repère du dernier comptage complet, avec le préfixe du dépôt."""
    return (
        Path.home()
        / COUNT_MARKER.parent.parent
        / kit_name(COUNT_MARKER.parent.name)
        / COUNT_MARKER.name
    )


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


def personal_source_dirs(path: Path) -> tuple[list[Path], list[Path]]:
    """Dossiers de la liste personnelle : ceux qui existent, puis ceux qui sont
    introuvables. Aucune liste : aucun dossier.

    Même format que la liste des mots à masquer, dont la lecture est reprise :
    un dossier par ligne, lignes vides et lignes commençant par « # » ignorées.
    Un nom sans chemin désigne un dossier de ~/.claude/projects.
    """
    projects = Path.home() / ".claude" / "projects"
    found: list[Path] = []
    missing: list[Path] = []
    for line in load_masked_words(path):
        # `projects / <chemin absolu>` rend le chemin absolu tel quel.
        folder = (projects / Path(line).expanduser()).resolve()
        target = found if folder.is_dir() else missing
        if folder not in target:
            target.append(folder)
    return found, missing


def write_count_marker(path: Path) -> None:
    """Note, hors du dépôt, la date de ce comptage complet, pour le rappel du
    hook conversation_guard.py. Rien d'autre : ni dossier, ni contenu."""
    marker = {"counted_at": datetime.now(UTC).isoformat()}
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Fichier temporaire au nom imprévisible, créé par `mkstemp` (jamais un
    # fichier existant, lecture réservée à l'utilisateur) : un fichier ou un lien
    # posé d'avance sous un nom deviné n'est jamais écrit. Même règle que le hook
    # (hook_support.write_state ; revue de sécurité de la PR).
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.stem}-", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(marker))
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def count_member(args: argparse.Namespace) -> None:
    """Compte les jetons du poste et met à jour le fichier du membre."""
    # kit.toml invalide : refus avant tout (KitValuesError, une RuntimeError,
    # dont le message finit par « Rien n'a été écrit »).
    load_kit_values()
    target = args.dir / member_file_name(args.member)
    rates = load_rates(args.dir / RATES_FILE)
    # Dossiers hors dépôt (liste personnelle), lus en plus de ceux du dépôt.
    # Avec --source, seuls les dossiers demandés sont lus.
    outside: list[Path] = []
    missing: list[Path] = []
    if args.source:
        sources: list[Path] = args.source
    else:
        # Le script vit dans le dépôt : on part de son propre dossier.
        sources = default_source_dirs(Path(__file__).resolve().parent)
        listed, missing = personal_source_dirs(personal_sources_file())
        # Un dossier du dépôt cité dans la liste reste un dossier du dépôt.
        repository = {source.resolve() for source in sources}
        outside = [folder for folder in listed if folder not in repository]
    sources = [*sources, *outside]
    if not sources:
        raise CountError("Aucun dossier de conversations trouvé.")
    for source in sources:
        if not source.is_dir():
            raise CountError(f"Dossier de conversations introuvable : {source}")
    # Avant d'écrire : la branche déclare le pilote de fusion et le poste l'a
    # réglé, pour que les PR du dessus intègrent ce comptage sans conflit
    # (merge_archives.py). `--no-merge-driver` saute ce contrôle pour une
    # destination qui ne sera jamais fusionnée (dépôt d'accueil, dépôt sans
    # pilote), mais jamais dans une destination qui déclare le pilote.
    if not args.no_merge_driver:
        check_archive_target(args.dir)
    elif (driver := declared_driver(args.dir)) is not None:
        raise CountError(
            "--no-merge-driver refusé : cette destination déclare un pilote de "
            f"fusion (merge={driver}) ; lancer le comptage sans cette option. "
            + NOTHING_WRITTEN
        )
    existing = read_usage(target) if target.exists() else []
    # Comptage complet : les coûts déposés par le dépôt d'accueil, lus et
    # vérifiés avant toute écriture.
    accueil = (
        []
        if args.source
        else read_accueil_costs(
            accueil_costs_file(Path(__file__).resolve().parent),
            rates,
            args.dir / RATES_FILE,
        )
    )

    # Fichiers listés une seule fois : ceux qu'on affiche sont ceux qu'on lit.
    files = [(s, p) for s in sources for p in sorted(s.rglob("*.jsonl"))]
    # Affichés à chaque comptage : un dossier manquant se voit aussitôt.
    print("Dossiers de conversations lus :")
    for source in sources:
        count = sum(1 for s, _ in files if s == source)
        note = " ; hors dépôt, liste personnelle" if source in outside else ""
        print(f"  {source} ({count} fichier(s){note})")
    for folder in missing:
        print(f"Dossier de la liste personnelle introuvable, ignoré : {folder}")
    report = read_requests(files, outside)
    fresh = build_rows(report.requests, rates)
    rows, kept, protected = merge_usage(existing, [*fresh, *accueil])
    write_rows(target, rows)
    if not args.source:
        # Comptage complet : le rappel du hook repart de cette date. Un repère
        # impossible à écrire ne fait pas échouer le comptage, déjà enregistré.
        try:
            write_count_marker(count_marker())
        except OSError as error:
            print(f"Repère du dernier comptage non écrit (rappel inchangé) : {error}")

    tokens: Counter[str] = Counter()
    for request in report.requests:
        tokens.update(request.tokens)
    cost = sum((Decimal(r["cout_usd"]) for r in rows), Decimal(0))
    print(f"{len(report.requests):,} requêtes lues sur ce poste :")
    for kind, label in TOKEN_TYPES.items():
        print(f"  {label:<20} {tokens[kind]:>15,} jetons")
    if report.unreadable_lines:
        print(f"{report.unreadable_lines} ligne(s) illisible(s) ignorée(s).")
    if report.assumed_one_hour:
        print(
            f"{report.assumed_one_hour} requête(s) sans détail du cache, "
            "comptée(s) au tarif du cache d'une heure."
        )
    if accueil:
        sessions = {row["session"] for row in accueil}
        accueil_cost = sum((Decimal(row["cout_usd"]) for row in accueil), Decimal(0))
        print(
            f"Coûts de l'accueil recopiés : {len(sessions)} conversation(s), "
            f"{accueil_cost:.2f} $"
        )
    if kept:
        print(f"{len(kept)} conversation(s) absente(s) du poste, lignes gardées.")
    if protected:
        print(
            f"Historique incomplet sur le poste, ancien comptage gardé : "
            f"{', '.join(protected)}"
        )
    print(f"{target} : {len(rows)} ligne(s), coût hypothétique {cost:.2f} $")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--member", help="prénom du membre dont on compte les jetons")
    action.add_argument(
        "--summary", action="store_true", help="totaux par membre et par mois"
    )
    action.add_argument(
        "--by-branch",
        action="store_true",
        help="totaux par branche Git (donc par PR), tous membres",
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path("docs") / "consommation-ia",
        help="dossier des tarifs et des comptages (par défaut : docs/consommation-ia)",
    )
    parser.add_argument(
        "--source",
        type=Path,
        action="append",
        help="dossier des conversations (par défaut : ceux de ce dépôt)",
    )
    parser.add_argument(
        "--no-merge-driver",
        action="store_true",
        help=(
            "écrire sans le contrôle du pilote de fusion des archives : "
            "destination jamais fusionnée ; refusé si elle déclare le pilote"
        ),
    )
    args = parser.parse_args(argv)
    try:
        if args.summary:
            print("\n".join(summarize(args.dir)))
        elif args.by_branch:
            print("\n".join(show_by_branch(args.dir)))
        else:
            count_member(args)
    except (CountError, StackCheckError, RuntimeError, OSError) as error:
        # RuntimeError : dépôt Git introuvable (default_source_dirs).
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
