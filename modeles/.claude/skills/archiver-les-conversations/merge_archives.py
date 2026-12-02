"""Pilote de fusion Git des archives de conversations et des comptages de jetons.

Une PR archive ses conversations et compte les jetons à chaque publication,
même au milieu de la pile (docs/outils.md, « Branche d'archivage et moment »).
Les PR du dessus intègrent ensuite ces
fichiers par une fusion. Sans ce pilote, Git y verrait un conflit : la même
conversation, archivée à deux moments sur deux branches, a deux contenus.

Ce conflit se tranche presque toujours de la même façon. Sur un poste, une conversation
ne fait que grandir : la bonne version est **la plus complète**. Git appelle ce
script à la place de sa fusion ligne à ligne, pour les fichiers que
`.gitattributes` lui confie (`merge=projet-archives`, nom réglé par `DRIVER_NAME`,
`projet` étant le préfixe du dépôt, `.claude/kit.toml`) :

- une conversation (`docs/archives/conversations/*.md`) : la version dont le
  dernier horodatage est le plus tardif. Le résultat est l'une des deux
  versions, mot pour mot : la fusion n'écrit aucun texte nouveau, donc aucune
  donnée personnelle. À dernière date égale, la plus longue, puis celle de la
  branche en cours ; mais si les deux ne comptent pas autant de mots masqués,
  aucune n'est choisie : le conflit est laissé à Git (`UndecidedMerge`, relevé
  par une revue de sécurité et la relecture de ses corrections) ;
- un comptage (`docs/consommation-ia/<prénom>.csv`) : pour chaque
  conversation, les lignes du côté qui a le plus de jetons ; une conversation
  présente d'un seul côté est gardée. Même règle que le comptage lui-même
  (`usage_files.merge_usage`).

Git exige que chaque copie du dépôt sache quelle commande lancer :
`SETUP_COMMANDS`, une fois par poste (skill `archiver-les-conversations`,
section 2). Sans ce réglage, Git revient à sa fusion ligne à ligne et signale
un conflit (vérifié avec Git 2.56) ; l'export et le comptage
refusent donc d'écrire tant qu'il manque (`check_archive_target`, ici, à côté
du pilote qu'il vérifie depuis une relecture structurelle ; il
lit le dépôt avec `stack_check.Repository`).

Code de sortie : 0 fusion faite (résultat écrit dans le fichier de la branche en
cours), 1 fichier illisible ou versions sans choix sûr : Git garde alors le
conflit, à régler en relançant l'export ou le comptage. Bibliothèque standard
seulement, modules voisins compris (`usage_files.py`, `stack_check.py`,
`redaction.py`) : Git le lance avec le Python des hooks, sans l'environnement du
backend.

Usage (par Git, jamais à la main) :
    merge_archives.py <ancêtre> <branche en cours> <autre branche> <chemin>
"""

from __future__ import annotations

import re
import sys
from collections.abc import Sequence
from pathlib import Path

# Lancé par Git avec `python -I`, qui n'ajoute pas le dossier du script au chemin
# d'import : il est ajouté ici, pour trouver usage_files.py et stack_check.py,
# versionnés à côté.
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Imports placés après l'ajout du dossier au chemin : seule façon de trouver les
# modules voisins sous `python -I` (même raison que dans les hooks ; ruff
# l'accepte après `sys.path.insert`).
from kit_values import KitValuesError, kit_name, load_kit_values
from redaction import MASK_REPLACEMENT
from stack_check import Repository, StackCheckError
from usage_files import CountError, merge_usage, read_usage, write_rows

# Nom du pilote, dans `.gitattributes` et dans le réglage de Git : nom du
# kit, renommé à l'usage avec le préfixe du dépôt (`driver_name`,
# `.claude/kit.toml`). `.gitattributes` ne lit pas kit.toml : le nom s'y
# écrit à la main, le même.
DRIVER_NAME = "projet-archives"

# Commande que Git lance, depuis la racine de la copie de travail. `%O`, `%A`,
# `%B` : fichiers temporaires de l'ancêtre, de la branche en cours et de l'autre
# branche ; `%P` : chemin du fichier dans le dépôt, que Git passe en un seul
# argument, sans que le shell l'interprète (vérifié avec un nom piégé, Git
# 2.56). Même Python que les hooks (`.claude/settings.json`), et comme eux sans
# téléchargement : Git lance le pilote par `sh`, qui lit la variable posée devant
# la commande ; sans elle, uv téléchargerait Python 3.12 sur un poste qui ne l'a
# pas (relevé par une revue de sécurité).
DRIVER_COMMAND = (
    "UV_PYTHON_DOWNLOADS=never uv run --no-project --python 3.12 python -I "
    ".claude/skills/archiver-les-conversations/merge_archives.py %O %A %B %P"
)

# Réglage à faire une fois par poste, après accord du membre : il vaut pour le
# dépôt et toutes ses copies de travail.
DRIVER_LABEL = "archives : garder la version la plus complète"
SETUP_COMMANDS = (
    f'git config merge.{DRIVER_NAME}.name "{DRIVER_LABEL}"',
    f'git config merge.{DRIVER_NAME}.driver "{DRIVER_COMMAND}"',
)

# Un fichier de chaque sorte écrite par le skill, relatif à la racine du dépôt :
# le contrôle avant écriture demande à Git quel pilote de fusion `.gitattributes`
# leur donne (les fichiers n'ont pas besoin d'exister).
ARCHIVE_SAMPLES: tuple[str, ...] = (
    "docs/archives/conversations/exemple.md",
    "docs/consommation-ia/exemple.csv",
)

# Fin de chaque refus de `check_archive_target`, le seul contrôle avant une
# écriture : les fonctions de stack_check.py qu'il appelle servent aussi à
# stack_status.py, qui ne fait que lire, et ne la portent donc pas.
NOTHING_WRITTEN = "Rien n'a été écrit."

# Horodatages écrits par l'export (« 2026-11-22 14:05 UTC ») : en-tête et chaque
# message. Au même format, ils se comparent comme des chaînes.
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC")


class UndecidedMerge(ValueError):
    """Deux versions différentes d'une archive, sans moyen sûr de choisir : le
    conflit est laissé à Git."""


def last_timestamp(text: str) -> str:
    """Dernier horodatage d'une archive (« » s'il n'y en a aucun) : celui de
    son dernier message, une conversation ne faisant que grandir.

    L'export départage autrement deux copies d'une conversation source
    (`export_conversations.completeness` : horodatage, puis nombre de
    messages) : il les lit avant tout masquage, la longueur n'y cache donc
    rien."""
    stamps = TIMESTAMP.findall(text)
    return max(stamps) if stamps else ""


def merge_conversation(ours: str, theirs: str) -> str:
    """La version au dernier message le plus tardif ; deux versions identiques
    donnent la même.

    Une version plus tardive a été exportée plus tard, sur le poste du membre,
    donc avec une liste de mots à masquer au moins aussi complète : la garder
    est sans risque.

    À dernière date égale, deux textes différents viennent de deux exports de
    la même conversation finie :
    - s'ils ne comptent pas autant de mots masqués (« [retiré] »), un mot l'est
      d'un seul côté : la longueur départagerait en faveur du nom en clair,
      plus long que « [retiré] » (relevé par une revue de sécurité).
      Aucune n'est choisie (`UndecidedMerge`) : la relance de l'export règle le
      conflit avec la liste de mots à jour ;
    - sinon, c'est le plus souvent un titre changé, repris dans l'en-tête de
      chaque sous-agent (renommage « PR #N : … » entre deux publications) : la
      plus longue, puis celle de la branche en cours. Laisser ce cas en conflit
      arrêtait chaque fusion de la pile (relecture des corrections d'une revue
      de sécurité)."""
    if ours == theirs:
        return ours
    ours_last, theirs_last = last_timestamp(ours), last_timestamp(theirs)
    if ours_last != theirs_last:
        return theirs if theirs_last > ours_last else ours
    if ours.count(MASK_REPLACEMENT) != theirs.count(MASK_REPLACEMENT):
        raise UndecidedMerge(
            "deux versions avec la même dernière date, qui ne comptent pas "
            "autant de mots masqués : un mot l'est d'un seul côté"
        )
    longer = len(theirs.encode("utf-8")) > len(ours.encode("utf-8"))
    return theirs if longer else ours


def merge_file(ours: Path, theirs: Path, path: str) -> None:
    """Écrit dans `ours` la fusion des deux versions du fichier `path`
    (`ValueError` si le type de fichier n'est pas prévu)."""
    if path.endswith(".md"):
        merged = merge_conversation(
            ours.read_text(encoding="utf-8"), theirs.read_text(encoding="utf-8")
        )
        ours.write_bytes(merged.encode("utf-8"))
    elif path.endswith(".csv"):
        # Comptages : par conversation, le côté qui a le plus de jetons ; à
        # égalité, la branche en cours, passée comme le nouveau comptage
        # (`CountError` si un fichier est illisible).
        rows, _, _ = merge_usage(read_usage(theirs), read_usage(ours))
        write_rows(ours, rows)
    else:
        raise ValueError(f"type de fichier non prévu : {path}")


# --- Contrôle avant écriture (export et comptage, jamais lancé par Git) ---


def driver_name() -> str:
    """Nom du pilote, avec le préfixe du dépôt (kit.toml)."""
    return kit_name(DRIVER_NAME)


def setup_commands(name: str) -> tuple[str, str]:
    """Les deux commandes du réglage du pilote `name` (`SETUP_COMMANDS` pour le
    nom du kit)."""
    return (
        f'git config merge.{name}.name "{DRIVER_LABEL}"',
        f'git config merge.{name}.driver "{DRIVER_COMMAND}"',
    )


def archive_driver_problem(repo: Repository) -> str | None:
    """Ce qui empêche d'écrire des archives sans risque de conflit, ou None :
    la branche ne déclare pas le pilote de fusion, ou le poste ne l'a pas
    réglé. Deux appels à Git, quel que soit le nombre de PR ouvertes."""
    name = driver_name()
    declared = repo.output("check-attr", "merge", "--", *ARCHIVE_SAMPLES)
    values = [line.rpartition(": ")[2] for line in declared.splitlines()]
    if len(values) != len(ARCHIVE_SAMPLES) or set(values) != {name}:
        return (
            "Cette branche ne déclare pas le pilote de fusion des archives "
            "(`.gitattributes` : branche sans doute partie avant son ajout) : la "
            "fusion de ses archives dans les PR du dessus ferait encore un conflit. "
            "Archiver sur une branche qui le déclare, puis inscrire le report dans la "
            "description de cette PR-ci (skill preparer-la-pr, section 6)."
        )
    configured = repo.optional_output("config", "--get", f"merge.{name}.driver")
    if configured != DRIVER_COMMAND:
        state = "n'est pas réglé" if configured is None else "est réglé autrement"
        return (
            f"Le pilote de fusion des archives {state} sur ce poste : sans lui, "
            "les PR du dessus feraient un conflit en intégrant ces archives. Le "
            "régler une fois, après accord du membre (skill "
            "archiver-les-conversations, section 2) : "
            + " ; puis ".join(f"`{command}`" for command in setup_commands(name))
            + "."
        )
    return None


def check_archive_target(start: Path) -> None:
    """Refuse (`StackCheckError`) d'écrire des archives ou des comptages dans le
    dépôt de `start` si une fusion pouvait ensuite y faire un conflit
    (`archive_driver_problem`). Hors d'un dépôt Git, rien ne sera fusionné :
    écriture permise. Le message finit toujours par « Rien n'a été écrit ».

    Un `.claude/kit.toml` invalide est refusé d'abord, même hors d'un dépôt :
    les noms propres au dépôt (pilote, liste des mots à masquer) en dépendent."""
    try:
        load_kit_values()
    except KitValuesError as error:
        raise StackCheckError(str(error)) from error
    try:
        repo = Repository.find(start)
        if repo is None:
            return
        problem = archive_driver_problem(repo)
    except StackCheckError as error:
        raise StackCheckError(f"{error} {NOTHING_WRITTEN}") from error
    if problem is not None:
        raise StackCheckError(f"{problem} {NOTHING_WRITTEN}")


# Nom d'un pilote de fusion recopié dans un message : forme d'un nom de pilote
# Git, longueur bornée ; sinon « (illisible) », jamais le texte lu.
DRIVER_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,64}")


def declared_driver(directory: Path) -> str | None:
    """Pilote de fusion auquel le dépôt qui contient `directory` confie les
    fichiers de ce dossier (`git check-attr merge`), ou None s'il n'en déclare
    aucun. Hors d'un dépôt Git : None. Sert de garde à
    `count_tokens.py --no-merge-driver`, qui refuse tout pilote déclaré : le
    nom est rendu pour le message."""
    repo = Repository.find(directory)
    if repo is None:
        return None
    try:
        sample = (directory.resolve() / "exemple.csv").relative_to(repo.root.resolve())
    except ValueError:
        # Racine et dossier écrits par deux chemins différents (lecteur
        # substitué) : on ne sait pas lire l'attribut, refus par prudence.
        return "(illisible)"
    declared = repo.output("check-attr", "merge", "--", sample.as_posix())
    value = declared.rpartition(": ")[2]
    if value in ("", "unspecified", "unset"):
        return None
    return value if DRIVER_PATTERN.fullmatch(value) else "(illisible)"


def declares_driver(directory: Path) -> bool:
    """Vrai si le dépôt qui contient `directory` déclare un pilote de fusion
    pour les fichiers de ce dossier (`declared_driver`)."""
    return declared_driver(directory) is not None


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 4:
        print(
            "Usage : merge_archives.py <ancêtre> <branche en cours> <autre branche> "
            "<chemin> (lancé par Git).",
            file=sys.stderr,
        )
        return 1
    _, ours, theirs, path = args
    try:
        merge_file(Path(ours), Path(theirs), path)
    except (OSError, UnicodeDecodeError, ValueError, CountError) as error:
        # Git garde le conflit : relancer l'export ou le comptage le règle.
        print(
            f"Pilote {DRIVER_NAME} : fusion impossible de {path} ({error}). Conflit "
            "laissé à Git : relancer l'export ou le comptage (skill "
            "archiver-les-conversations).",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
