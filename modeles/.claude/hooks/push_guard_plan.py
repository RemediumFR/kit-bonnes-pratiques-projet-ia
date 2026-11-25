"""Plan du mode boosté et état de la conversation (pour push_guard.py).

Lecture et vérification de `docs/plans-boost/<nom>.md` (plan absent, vide ou
illisible : PlanError), et fichier d'état d'une conversation en mode boosté.
Décision : docs/outils.md, « Mode boosté ».
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

from hook_support import read_state, safe_name, user_state_dir, write_state

BOOST_PREFIX = "boost/"


PLAN_DIR = Path("docs") / "plans-boost"


PLAN_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")


BOOST_BRANCH = re.compile(r"boost/[a-z0-9][a-z0-9-]*(?:/[a-z0-9][a-z0-9-]*)*")


# Base de la première PR du plan : un nom de branche ordinaire (ceux qu'impose
# `CLAUDE.md`), sans caractère que Git permet mais qu'un shell interpréterait.
SAFE_NAME = re.compile(r"[A-Za-z0-9._][A-Za-z0-9._/-]*")


MAX_BRANCH_LENGTH = 100


MAX_PLAN_BYTES = 100_000


DIGEST = re.compile(r"[0-9a-f]{64}")


# Pause du mode boosté : arrêt et confirmation après N PR publiées depuis la
# validation. 5 par défaut ; chaque
# plan peut fixer N, de 1 à 10, par une ligne « Pause : toutes les N PR »
# (docs/plans-boost/README.md). Une autre valeur fait refuser le plan : une faute
# de frappe ne doit jamais retirer la pause.
DEFAULT_PAUSE = 5


MAX_PAUSE = 10


# La ligne commence par « Pause : » (puce de liste ou gras admis) ; sa valeur est
# vérifiée à part, pour refuser ce qui ressemble à une pause mal écrite.
PAUSE_LINE = re.compile(r"\s*(?:[-*]\s+)?\**Pause\**\s*:\s*\**(?P<value>.*?)\s*")


PAUSE_VALUE = re.compile(r"toutes les (?P<count>[0-9]{1,2}) PR\.?")


class PlanError(Exception):
    """Plan absent, vide ou illisible ; le message dit pourquoi, en français."""


@dataclass(frozen=True)
class PlannedPr:
    """Une PR du plan : sa branche et la branche qu'elle vise."""

    branch: str
    base: str


@dataclass(frozen=True)
class Plan:
    """Un plan lu et vérifié."""

    name: str
    path: Path
    digest: str
    prs: tuple[PlannedPr, ...]
    pause: int = DEFAULT_PAUSE

    def base_of(self, branch: str) -> str | None:
        """Base prévue pour la PR de `branch`, ou None si elle n'est pas au plan."""
        for pr in self.prs:
            if pr.branch == branch:
                return pr.base
        return None


@dataclass
class State:
    """Ce que le script retient d'une conversation en mode boosté."""

    plan: str
    path: str
    digest: str
    activated_at: str
    opened: list[str] = field(default_factory=list)


def read_plan(path: Path, name: str) -> Plan:
    """Lit et vérifie le plan ; PlanError s'il est absent, vide ou illisible."""
    shown = f"{PLAN_DIR.as_posix()}/{name}.md"
    if not path.is_file():
        raise PlanError(f"plan absent ({shown} introuvable)")
    try:
        size = path.stat().st_size
        data = path.read_bytes() if size <= MAX_PLAN_BYTES else b""
    except OSError:
        raise PlanError(f"plan illisible ({shown} ne peut pas être lu)") from None
    if size > MAX_PLAN_BYTES:
        raise PlanError(f"plan illisible ({shown} dépasse {MAX_PLAN_BYTES} octets)")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise PlanError(f"plan illisible ({shown} n'est pas en UTF-8)") from None
    if not text.strip():
        raise PlanError(f"plan vide ({shown})")
    prs = _parse_table(text, shown)
    # Empreinte sur le texte aux fins de ligne LF (décidé) : un
    # checkout Windows (CRLF) du même plan avait suspendu le mode boosté, alors
    # que son contenu n'avait pas changé (`git diff` vide).
    digest = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
    return Plan(name, path, digest, prs, _parse_pause(text, shown))


def _parse_pause(text: str, shown: str) -> int:
    """La pause du plan : sa ligne « Pause : toutes les N PR », ou 5 sans ligne."""
    values = [
        match["value"]
        for line in text.splitlines()
        if (match := PAUSE_LINE.fullmatch(line)) is not None
    ]
    if not values:
        return DEFAULT_PAUSE
    if len(values) > 1:
        raise PlanError(f"plan illisible ({shown} : plusieurs lignes « Pause : »)")
    value = values[0].strip("*").strip()
    match = PAUSE_VALUE.fullmatch(value)
    count = int(match["count"]) if match is not None else 0
    if not 1 <= count <= MAX_PAUSE:
        raise PlanError(
            f"plan illisible ({shown} : pause « {safe_name(value)} » invalide ; "
            f"écrire « Pause : toutes les N PR », N de 1 à {MAX_PAUSE})"
        )
    return count


def _cells(line: str) -> list[str]:
    """Cellules d'une ligne de tableau Markdown, sans espaces ni `code`."""
    inner = line.strip().removeprefix("|").removesuffix("|")
    cells = re.split(r"(?<!\\)\|", inner)
    return [cell.strip().strip("`*").strip() for cell in cells]


def _parse_table(text: str, shown: str) -> tuple[PlannedPr, ...]:
    """Le tableau des PR : colonnes « Branche » et « Base », une ligne par PR."""
    lines = text.splitlines()
    tables: list[tuple[int, int, list[list[str]]]] = []
    index = 0
    while index < len(lines):
        header = _cells(lines[index]) if lines[index].lstrip().startswith("|") else []
        names = [cell.lower() for cell in header]
        if "branche" in names and "base" in names:
            separator = lines[index + 1] if index + 1 < len(lines) else ""
            if "-" not in separator or separator.strip(" |:-\t"):
                raise PlanError(
                    f"plan illisible ({shown} : ligne de séparation `|---|` "
                    "absente sous l'en-tête du tableau)"
                )
            rows: list[list[str]] = []
            index += 2  # en-tête et ligne de séparation
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                rows.append(_cells(lines[index]))
                index += 1
            tables.append((names.index("branche"), names.index("base"), rows))
            continue
        index += 1
    if not tables:
        raise PlanError(
            f"plan illisible ({shown} : aucun tableau avec les colonnes "
            "« Branche » et « Base »)"
        )
    if len(tables) > 1:
        raise PlanError(f"plan illisible ({shown} : plusieurs tableaux des PR)")
    branch_column, base_column, rows = tables[0]
    if not rows:
        raise PlanError(f"plan vide ({shown} : aucune PR dans le tableau)")
    prs: list[PlannedPr] = []
    for number, row in enumerate(rows, start=1):
        if len(row) <= max(branch_column, base_column):
            raise PlanError(f"plan illisible ({shown}, PR {number} : ligne incomplète)")
        prs.append(
            _planned_pr(row[branch_column], row[base_column], number, prs, shown)
        )
    return tuple(prs)


def _planned_pr(
    branch: str, base: str, number: int, previous: Sequence[PlannedPr], shown: str
) -> PlannedPr:
    """Vérifie une ligne du tableau ; la pile reste en une seule ligne."""
    where = f"{shown}, PR {number}"
    if not is_boost_branch(branch):
        raise PlanError(
            f"plan illisible ({where} : la branche « {safe_name(branch)} » doit "
            f"commencer par {BOOST_PREFIX}, en minuscules, chiffres et tirets)"
        )
    if any(pr.branch == branch for pr in previous):
        raise PlanError(f"plan illisible ({where} : branche « {branch} » en double)")
    if previous:
        if base != previous[-1].branch:
            raise PlanError(
                f"plan illisible ({where} : sa base doit être la branche de la PR "
                f"{number - 1}, « {previous[-1].branch} », pour garder la pile en "
                "une seule ligne)"
            )
    elif not SAFE_NAME.fullmatch(base) or len(base) > MAX_BRANCH_LENGTH:
        raise PlanError(
            f"plan illisible ({where} : base « {safe_name(base)} » invalide)"
        )
    return PlannedPr(branch, base)


def is_boost_branch(name: str) -> bool:
    return len(name) <= MAX_BRANCH_LENGTH and BOOST_BRANCH.fullmatch(name) is not None


def load_state(path: Path) -> State | None:
    """État de la conversation ; absent, illisible ou douteux : None (mode normal)."""
    raw = read_state(path)
    if raw is None:
        return None
    plan, plan_path, digest = raw.get("plan"), raw.get("path"), raw.get("digest")
    activated_at, opened = raw.get("activated_at"), raw.get("opened")
    if not (
        isinstance(plan, str)
        and PLAN_NAME.fullmatch(plan)
        and isinstance(plan_path, str)
        and Path(plan_path).name == f"{plan}.md"
        and Path(plan_path).parent.as_posix().endswith(PLAN_DIR.as_posix())
        and isinstance(digest, str)
        and DIGEST.fullmatch(digest)
        and isinstance(activated_at, str)
        and isinstance(opened, list)
        and len(opened) <= 1000
        and all(isinstance(head, str) and is_boost_branch(head) for head in opened)
    ):
        return None
    return State(plan, plan_path, digest, activated_at, list(opened))


def save_state(path: Path, state: State) -> None:
    """Écrit l'état en une fois (module commun aux hooks)."""
    write_state(path, asdict(state))


def default_state_dir() -> Path:
    """Dossier d'état, hors du dépôt, propre à l'utilisateur (module commun)."""
    return user_state_dir("projet-push-guard")  # <à adapter : nom du projet>
