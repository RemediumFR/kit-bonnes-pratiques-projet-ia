"""Comptage des jetons Claude Code du poste, tous projets, au format du kit.

Collecte lancée à la main depuis l'accueil
(`python -I outils/compter_jetons.py`). Pour chaque dépôt géré (règles `Read`
de `.claude/settings.json`) et pour l'accueil lui-même, elle lit les
conversations du poste (`~/.claude/projects/`) et écrit
`journal/<projet>/jetons.csv` : une ligne par conversation, branche, jour,
modèle, vitesse et palier, avec les jetons, les prix et le coût au tarif de
l'API. Le coût est hypothétique : un forfait n'est pas facturé au jeton.

Elle n'écrit rien dans les dépôts : des fichiers de `journal/` changent, et les
fichiers de passage des coûts de l'accueil (plus bas), hors de tout dépôt. Elle
n'utilise pas le réseau. Aucun contenu de conversation n'est recopié : des
nombres, des identifiants de conversation et des noms de branche.

Le calcul est celui du kit, sans copie : le kit se reconnaît, parmi les dépôts
gérés, à son dossier `modeles/.claude/skills`. Les modules du skill
`archiver-les-conversations` (tous ses fichiers `.py`, sans ses tests) et la
table des tarifs y sont lus par Git sur `origin/main` (ou `main`), extraits
dans un dossier temporaire, puis importés.
Seule l'écriture diffère : on appelle les fonctions de lecture et de calcul de
`count_tokens.py`, pas sa commande.

Elle relève aussi la ligne repère des sessions lancées depuis l'accueil
(`ACCUEIL-LANCEMENT L001 | …`, premier message de la session) et écrit
`journal/reperes.csv` : repère, projet, conversation. Avec
`journal/lancements.csv`, cela donne le coût de chaque lancement.

Coûts de l'accueil recopiés dans le comptage d'un dépôt (à l'essai) : une
conversation de l'accueil que le registre des lancements rattache à un seul
dépôt géré est déposée dans `~/.claude/accueil-couts/<dossier>.csv`, où
`<dossier>` est le nom que Claude Code donne au dossier de conversations de ce
dépôt (fonction `accueil_costs_file` du kit). Le comptage complet du dépôt
(`count_tokens.py`) lit ce fichier et ajoute ses lignes sous la mention
« (accueil) ». Seuls des nombres, des jours, des modèles et des identifiants de
conversation y sont écrits : la branche devient « (accueil) ». Une conversation
rattachée à deux dépôts reste comptée dans l'accueil seulement.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import io
import json
import re
import sys
import tarfile
import tempfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from types import ModuleType

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import lister_skills

ACCUEIL = TOOLS.parent
KIT_SKILL = "modeles/.claude/skills/archiver-les-conversations"
KIT_RATES = "modeles/docs/consommation-ia/tarifs.csv"
# Extraits sous ce chemin, dans le dossier temporaire : `kit_values.py` y
# cherche `.claude/kit.toml` deux dossiers plus haut, donc dans ce dossier
# temporaire, où il n'y en a pas. Les valeurs du kit s'appliquent.
EXTRACT_DIR = Path(".claude") / "skills" / "archiver-les-conversations"
GIT_TIMEOUT = 30  # secondes, par commande Git
USAGE_FILE = "jetons.csv"
MARKS_FILE = "reperes.csv"
LAUNCHES_FILE = "lancements.csv"
LAUNCH_COLUMNS = ("conversation_accueil", "depot")
MARK = re.compile(r"ACCUEIL-LANCEMENT (L\d{3,})\b")
TOKEN_LABELS = ("entree", "ecriture_cache_5min", "ecriture_cache_1h", "lecture_cache")
# Nom d'un module du kit extrait : un module Python importable, sans dossier.
# Un nom avec « \ » ou « .. » s'écrirait hors du dossier d'extraction sous
# Windows (revue de sécurité de la pile).
MODULE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\.py")


class CollectError(Exception):
    """La collecte ne peut pas commencer : message à afficher tel quel."""


def kit_folder(folders: list[Path]) -> Path:
    """Le kit, parmi les dépôts gérés : le premier qui a `modeles/.claude/skills`."""
    for folder in folders:
        if (folder / lister_skills.KIT_SKILLS).is_dir():
            return folder
    raise CollectError(
        "kit introuvable : aucun dépôt géré (règles Read de .claude/settings.json) "
        f"n'a de dossier {lister_skills.KIT_SKILLS}"
    )


def kit_modules(kit: Path, ref: str) -> dict[str, bytes]:
    """Modules du skill du kit sur `ref` : ses fichiers `.py` du premier
    niveau (ni tests ni sous-dossier), lus en une seule commande Git. Tout
    module que le comptage importe en fait partie, sans liste à tenir."""
    archive = lister_skills.git(
        kit, "archive", "--format=tar", f"{ref}:{KIT_SKILL}", timeout=GIT_TIMEOUT
    )
    modules: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            # `MODULE_NAME` contient l'ancien filtre (ni « / », finit par
            # « .py ») et refuse aussi « \ », « .. » et tout nom non importable.
            if member.isfile() and MODULE_NAME.fullmatch(member.name):
                handle = tar.extractfile(member)
                if handle is not None:
                    modules[member.name] = handle.read()
    return modules


def extraction_folder(path: str) -> bool:
    """Vrai pour un dossier d'extraction des modules du kit, de ce comptage ou
    d'un précédent (même processus)."""
    return Path(path).parts[-len(EXTRACT_DIR.parts) :] == EXTRACT_DIR.parts


def load_kit(kit: Path, target: Path) -> tuple[ModuleType, Path, str]:
    """Extrait du kit (`origin/main`, sinon `main`) les modules du comptage et
    les tarifs. Rend le module `count_tokens`, le fichier des tarifs et la
    référence lue avec son commit."""
    folder = target / EXTRACT_DIR
    folder.mkdir(parents=True)
    try:
        ref = lister_skills.main_ref(kit, timeout=GIT_TIMEOUT)
        modules = kit_modules(kit, ref)
        # Écrits un par un, sous un nom sans dossier : jamais `extractall`.
        for name, data in modules.items():
            (folder / name).write_bytes(data)
        rates = target / "tarifs.csv"
        rates.write_bytes(
            lister_skills.git(kit, "show", f"{ref}:{KIT_RATES}", timeout=GIT_TIMEOUT)
        )
        short = lister_skills.git(kit, "rev-parse", "--short", ref, timeout=GIT_TIMEOUT)
        commit = short.decode().strip()
    except (lister_skills.SkillsError, tarfile.TarError) as error:
        raise CollectError(f"kit illisible ({error})") from error
    # Modules d'un comptage précédent (même processus) : relus depuis ce kit.
    # Ceux d'une extraction précédente partent aussi, même absents de ce kit,
    # pour qu'un module manquant se voie à l'import.
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and extraction_folder(str(Path(path).parent)):
            del sys.modules[name]
    for name in modules:
        sys.modules.pop(name.removesuffix(".py"), None)
    sys.path.insert(0, str(folder))
    try:
        tools = importlib.import_module("count_tokens")
        # Le dépôt des coûts de l'accueil a besoin de ce module : un kit plus
        # ancien est refusé ici, avant toute écriture, et non en cours de dépôt.
        importlib.import_module("accueil_costs")
    except (ImportError, AttributeError) as error:
        raise CollectError(f"modules du kit inutilisables ({error})") from error
    finally:
        # Des modules du kit ajoutent eux-mêmes leur dossier au chemin
        # d'import (merge_archives.py, que Git lance par `python -I`) : tout
        # dossier d'extraction en sort, pas seulement celui ajouté ici.
        sys.path[:] = [entry for entry in sys.path if not extraction_folder(entry)]
    return tools, rates, f"{ref} au {commit}"


def project_of(folder: Path, kit_tools: ModuleType) -> tuple[str, list[Path]]:
    """Nom du projet et dossiers de ses conversations.

    Une copie de travail d'un dépôt géré est comptée avec son dépôt principal :
    le projet porte le nom du dossier principal.
    """
    try:
        roots = kit_tools.worktree_roots(folder)
        sources = kit_tools.default_source_dirs(folder)
    except RuntimeError:
        # Pas un dépôt Git : seulement le dossier de conversations à son nom.
        name = kit_tools.claude_folder_name(folder)
        home = Path.home() / ".claude" / "projects"
        found = sorted(home.iterdir()) if home.is_dir() else []
        return folder.name, [p for p in found if p.name.lower() == name]
    return roots[0].name, sources


def first_user_text(path: Path) -> str:
    """Texte du premier message d'un membre dans une conversation."""
    with path.open(encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            try:
                entry = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(entry, dict) or entry.get("type") != "user":
                continue
            message = entry.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                return " ".join(
                    str(part.get("text", ""))
                    for part in content
                    if isinstance(part, dict) and part.get("type") == "text"
                )
    return ""


def launch_marks(sources: list[Path]) -> dict[str, str]:
    """Repère de lancement de chaque conversation qui en porte un."""
    marks: dict[str, str] = {}
    for source in sources:
        for path in sorted(source.glob("*.jsonl")):
            found = MARK.search(first_user_text(path)[:400])
            if found:
                marks[path.stem] = found.group(1)
    return marks


def count_project(
    kit_tools: ModuleType,
    rates: list[object],
    sources: list[Path],
    target: Path,
    written: list[Path],
) -> list[dict[str, str]]:
    """Compte un projet et écrit son fichier, noté dans `written` ; rend ses
    lignes."""
    files = [(s, p) for s in sources for p in sorted(s.rglob("*.jsonl"))]
    existing = kit_tools.read_usage(target) if target.exists() else []
    if not files:
        return existing
    fresh = kit_tools.build_rows(kit_tools.read_requests(files).requests, rates)
    rows, _, _ = kit_tools.merge_usage(existing, fresh)
    target.parent.mkdir(parents=True, exist_ok=True)
    kit_tools.write_rows(target, rows)
    written.append(target)
    return list(rows)


def summary(name: str, rows: list[dict[str, str]]) -> str:
    """Une ligne par projet : conversations, jetons et coût, par modèle."""
    cost: dict[str, Decimal] = defaultdict(Decimal)
    for row in rows:
        cost[row["modele"]] += Decimal(row["cout_usd"])
    prompt = sum(int(row[f"jetons_{label}"]) for row in rows for label in TOKEN_LABELS)
    output = sum(int(row["jetons_sortie"]) for row in rows)
    sessions = len({row["session"] for row in rows})
    by_model = ", ".join(
        f"{model} {amount:.2f} $" for model, amount in sorted(cost.items())
    )
    total = sum(cost.values(), Decimal(0))
    return (
        f"- {name} : {sessions} conversation(s), {prompt:,} jetons lus ou écrits "
        f"en entrée, {output:,} en sortie, {total:.2f} $ ({by_model})."
    )


def launches_by_conversation(path: Path) -> tuple[dict[str, set[str]], str | None]:
    """Dépôts que le registre des lancements rattache à chaque conversation de
    l'accueil. Rend aussi la raison pour laquelle rien n'est déposé (registre
    absent, vide, sans en-tête, ligne mal formée), ou None."""
    try:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.reader(handle, delimiter=";")
            header = next(reader, None)
            if header is None:
                return {}, "registre des lancements vide"
            if not all(column in header for column in LAUNCH_COLUMNS):
                return {}, (
                    "registre des lancements sans en-tête "
                    f"({', '.join(LAUNCH_COLUMNS)} attendues en première ligne)"
                )
            positions = [header.index(column) for column in LAUNCH_COLUMNS]
            depots: dict[str, set[str]] = defaultdict(set)
            for line, values in enumerate(reader, start=2):
                if not values:
                    continue
                if len(values) != len(header):
                    return {}, f"registre des lancements, ligne {line} : colonnes"
                conversation, depot = (values[p].strip() for p in positions)
                if not conversation or not depot:
                    return {}, f"registre des lancements, ligne {line} : vide"
                depots[conversation].add(depot)
    except FileNotFoundError:
        return {}, "registre des lancements absent"
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        return {}, f"registre des lancements illisible ({type(error).__name__})"
    return dict(depots), None


def deposit_accueil_costs(
    kit_tools: ModuleType,
    accueil_rows: list[dict[str, str]],
    launches: dict[str, set[str]],
    depots: dict[str, Path],
    written: list[Path],
) -> list[str]:
    """Écrit le fichier de passage de chaque dépôt que le registre nomme seul
    pour au moins une conversation de l'accueil, noté dans `written`. Rend une
    ligne par dépôt."""
    sessions: dict[str, set[str]] = defaultdict(set)
    for conversation, names in launches.items():
        if len(names) == 1:
            sessions[next(iter(names))].add(conversation)
    lines: list[str] = []
    for name in sorted(sessions):
        folder = depots.get(name)
        if folder is None:
            lines.append(
                f"- {name} : pas un dépôt géré, coûts de l'accueil non déposés."
            )
            continue
        try:
            target = kit_tools.accueil_costs_file(folder)
        except RuntimeError:
            lines.append(
                f"- {name} : pas un dépôt Git, coûts de l'accueil non déposés."
            )
            continue
        rows = [
            {**row, "branche": kit_tools.FROM_ACCUEIL}
            for row in accueil_rows
            if row["session"] in sessions[name]
        ]
        target.parent.mkdir(parents=True, exist_ok=True)
        kit_tools.write_rows(target, rows)
        written.append(target)
        cost = sum((Decimal(row["cout_usd"]) for row in rows), Decimal(0))
        count = len({row["session"] for row in rows})
        lines.append(
            f"- {name} : {count} conversation(s) de l'accueil déposée(s), "
            f"{cost:.2f} $, dans ~/.claude/accueil-couts/{target.name}."
        )
    return lines


def write_marks(path: Path, marks: list[tuple[str, str, str]]) -> None:
    """Écrit les repères d'un coup, comme `write_rows` du kit : un fichier
    temporaire, puis remplacé. Une panne en cours d'écriture laisse l'ancien
    fichier entier ; le fichier temporaire est retiré."""
    temporary = path.with_suffix(".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter=";", lineterminator="\n")
            writer.writerow(["repere", "projet", "conversation"])
            writer.writerows(marks)
        temporary.replace(path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise


def collect(
    settings: Path,
    journal: Path,
    accueil: Path = ACCUEIL,
    written: list[Path] | None = None,
) -> list[str]:
    """Compte les jetons du poste ; rend les lignes du bilan. Chaque fichier
    écrit est noté dans `written`, pour qu'une erreur en cours de route dise ce
    qui l'a déjà été (`failure_message`)."""
    written = [] if written is None else written
    try:
        managed = lister_skills.managed_folders(settings)
    except (OSError, ValueError, AttributeError) as error:
        raise CollectError(
            f"{settings.name} illisible ({type(error).__name__})"
        ) from error
    kit = kit_folder(managed)
    lines: list[str] = []
    marks: list[tuple[str, str, str]] = []
    with tempfile.TemporaryDirectory() as temporary:
        kit_tools, rates_file, read_at = load_kit(kit, Path(temporary))
        rates = kit_tools.load_rates(rates_file)
        lines.append(
            f"Comptage des jetons du poste, calcul et tarifs du kit ({read_at})."
        )
        projects: dict[str, list[Path]] = {}
        depots: dict[str, Path] = {}
        accueil_name = ""
        for folder in [*managed, accueil]:
            if not folder.is_dir():
                lines.append(f"- {folder.name} : dossier absent, non compté.")
                continue
            name, sources = project_of(folder, kit_tools)
            known = projects.setdefault(name, [])
            known.extend(source for source in sources if source not in known)
            if folder == accueil:
                accueil_name = name
            else:
                depots.setdefault(name, folder)
        # None tant que l'accueil n'a pas été compté : ses coûts ne sont alors
        # pas déposés (un fichier vide remplacerait le dépôt précédent).
        accueil_rows: list[dict[str, str]] | None = None
        for name, folders in projects.items():
            try:
                rows = count_project(
                    kit_tools, rates, folders, journal / name / USAGE_FILE, written
                )
            except (kit_tools.CountError, OSError) as error:
                lines.append(f"- {name} : comptage impossible ({error}).")
                continue
            if name == accueil_name:
                accueil_rows = rows
            lines.append(
                summary(name, rows) if rows else f"- {name} : aucune conversation."
            )
            marks.extend(
                (mark, name, session)
                for session, mark in sorted(launch_marks(folders).items())
            )
        journal.mkdir(parents=True, exist_ok=True)
        write_marks(journal / MARKS_FILE, sorted(marks))
        written.append(journal / MARKS_FILE)
        lines.append(
            f"{len(marks)} session(s) lancée(s) depuis l'accueil retrouvée(s)."
        )
        launches, problem = launches_by_conversation(journal / LAUNCHES_FILE)
        if accueil_rows is None:
            lines.append(
                "Coûts de l'accueil non déposés : comptage de l'accueil impossible."
            )
        elif problem:
            lines.append(f"Coûts de l'accueil non déposés : {problem}.")
        else:
            lines.append("Coûts de l'accueil déposés pour le comptage des dépôts :")
            lines.extend(
                deposit_accueil_costs(
                    kit_tools, accueil_rows, launches, depots, written
                )
                or ["- aucune conversation rattachée à un seul dépôt."]
            )
    lines.append(
        "Coût hypothétique, au tarif de l'API : le forfait n'est pas facturé au jeton."
    )
    return [lister_skills.clean(line) for line in lines]


def failure_message(error: object, written: list[Path]) -> str:
    """Message d'un comptage arrêté par une erreur. « Rien n'a été écrit »
    seulement si c'est vrai ; sinon, les fichiers déjà écrits, chacun complet
    (écrit d'un coup), le reste laissé tel quel."""
    reason = lister_skills.clean(error)
    if not written:
        return f"Comptage impossible : {reason}. Rien n'a été écrit."
    files = ", ".join(lister_skills.clean(path) for path in written)
    return (
        f"Comptage interrompu : {reason}. Déjà écrits, complets : {files}. "
        "Le reste n'a pas été écrit : relancer le comptage."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--settings", type=Path, default=lister_skills.DEFAULT_SETTINGS)
    parser.add_argument("--journal", type=Path, default=ACCUEIL / "journal")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    written: list[Path] = []
    try:
        print("\n".join(collect(args.settings, args.journal, written=written)))
    except (CollectError, OSError) as error:
        print(failure_message(error, written))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
