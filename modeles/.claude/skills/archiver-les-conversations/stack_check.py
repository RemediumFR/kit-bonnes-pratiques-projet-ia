"""Contrôle avant d'archiver les conversations ou de compter les jetons.

Les deux scripts du skill réécrivent des fichiers que toutes les PR partagent :
les conversations (`docs/archives/conversations/`) et les comptages
(`docs/consommation-ia/`). Ils ne connaissent que la branche ouverte. Si une
autre PR ouverte porte déjà des archives ou des comptages que cette branche n'a
pas (une PR plus haute dans la pile, ou une branche partie de `main` alors que
rien n'y est fusionné), écrire ici les réécrirait en arrière et ferait des
conflits à la fusion (problème constaté dans le projet d'origine).

Ce module demande donc à GitHub (outil `gh`) la liste des PR ouvertes, et
refuse l'écriture si l'une d'elles contient des commits sur ces dossiers absents
de la branche ouverte. Sans réponse de GitHub, il refuse aussi (décision
d'équipe) : écrire sans vérifier, c'est le problème à éviter.

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
`stack_status.py` (même dossier) réutilise ce module pour dire, avant d'envoyer
une branche, si elle est posée sur le haut de la pile.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

# Dossiers partagés par toutes les PR, relatifs à la racine du dépôt.
ARCHIVE_PATHS: tuple[str, ...] = ("docs/archives/conversations", "docs/consommation-ia")

# PR ouvertes lues au plus : bien au-delà de la pile de l'équipe (une trentaine
# de PR ouvertes en même temps dans le projet d'origine). `gh pr list` n'en rend que 30 par défaut.
MAX_PULL_REQUESTS = 1000

# Identifiant complet d'un commit : il est passé à Git, on le vérifie avant.
COMMIT_ID = re.compile(r"[0-9a-f]{40}")

GH_MISSING = (
    "GitHub est injoignable : l'outil `gh` est introuvable sur ce poste. "
    "L'installer (https://cli.github.com), s'y connecter avec `gh auth login`, "
    "puis relancer."
)
GH_FAILED = (
    "GitHub ne répond pas : vérifier la connexion à internet et la connexion de "
    "`gh` (`gh auth status`, sinon `gh auth login`), puis relancer. Message de "
    "gh : {detail}"
)

# Ajouté par le seul appelant qui écrit (`check_archive_target`) : les fonctions
# communes servent aussi à stack_status.py, qui ne fait que lire.
NOTHING_WRITTEN = "Rien n'a été écrit."


class StackCheckError(Exception):
    """Le contrôle refuse, ou n'a pas pu se faire ; le message dit pourquoi et
    quoi faire."""


@dataclass(frozen=True)
class OpenPullRequest:
    """Une PR ouverte : son numéro, sa branche, la branche qu'elle vise (sa
    base) et le dernier commit de sa branche."""

    number: int
    branch: str
    base: str
    head: str

    @property
    def name(self) -> str:
        """« PR #60 (docs/organisation-equipe) », dans les messages."""
        return f"PR #{self.number} ({self.branch})"

    @property
    def short_name(self) -> str:
        """« PR #60 », quand la branche alourdirait le message."""
        return f"PR #{self.number}"


def run_command(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Lance une commande sans shell, en lisant sa sortie."""
    # Programme trouvé par shutil.which et arguments fixés par les modules du
    # skill (un identifiant de commit est vérifié avant, COMMIT_ID ; un nom de
    # branche aussi, et toujours passé en `refs/heads/<nom>`) : aucune saisie
    # extérieure ne peut modifier la commande (règle ruff S603 levée ici).
    return subprocess.run(  # noqa: S603
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _existing_folder(start: Path) -> Path:
    """`start`, ou son plus proche parent qui existe (le dossier d'arrivée de
    l'export peut ne pas encore exister)."""
    folder = start.resolve()
    while not folder.is_dir() and folder != folder.parent:
        folder = folder.parent
    return folder


def open_pull_requests(start: Path) -> list[OpenPullRequest]:
    """PR ouvertes du dépôt de `start`, selon GitHub (`StackCheckError` sans
    réponse, ou si la réponse est illisible)."""
    gh = shutil.which("gh")
    if gh is None:
        raise StackCheckError(GH_MISSING)
    result = run_command(
        [
            gh,
            "pr",
            "list",
            "--state",
            "open",
            "--limit",
            str(MAX_PULL_REQUESTS),
            "--json",
            "number,headRefName,baseRefName,headRefOid",
        ],
        _existing_folder(start),
    )
    if result.returncode != 0:
        detail = (result.stderr.strip().splitlines() or ["(aucun)"])[0]
        raise StackCheckError(GH_FAILED.format(detail=detail))
    try:
        items = json.loads(result.stdout)
        pulls = [
            OpenPullRequest(
                number=int(item["number"]),
                branch=str(item["headRefName"]),
                base=str(item["baseRefName"]),
                head=str(item["headRefOid"]),
            )
            for item in items
        ]
    except (ValueError, TypeError, KeyError) as error:
        raise StackCheckError(f"Réponse de GitHub illisible ({error}).") from error
    for pull in pulls:
        if not COMMIT_ID.fullmatch(pull.head):
            raise StackCheckError(
                f"Réponse de GitHub illisible : commit inattendu pour la PR "
                f"#{pull.number}."
            )
    return pulls


class Repository:
    """Dépôt Git du poste qui contient `start`, lu sans shell.

    Une seule règle pour les erreurs de Git : `output` refuse
    (`StackCheckError`) dès que Git échoue, pour ne jamais conclure sur une
    réponse incomplète ; `run` et `optional_output` servent aux commandes dont
    l'échec est une réponse normale (« ce commit n'existe pas »)."""

    def __init__(self, start: Path) -> None:
        git = shutil.which("git")
        if git is None:
            raise StackCheckError("Git est introuvable sur ce poste.")
        result = run_command(
            [git, "rev-parse", "--show-toplevel"], _existing_folder(start)
        )
        if result.returncode != 0:
            raise StackCheckError(
                f"{start} n'est pas dans un dépôt Git : impossible de vérifier les "
                "autres PR."
            )
        self.git = git
        self.root = Path(result.stdout.strip())

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Lance Git dans le dépôt, sans regarder son code de sortie."""
        return run_command([self.git, *args], self.root)

    def output(self, *args: str) -> str:
        """Sortie de Git (`StackCheckError` s'il échoue)."""
        result = self.run(*args)
        if result.returncode != 0:
            detail = (result.stderr.strip().splitlines() or ["(aucun message)"])[0]
            raise StackCheckError(f"Git a échoué (`git {args[0]}`) : {detail}")
        return result.stdout.strip()

    def optional_output(self, *args: str) -> str | None:
        """Sortie de Git, ou None s'il échoue ou ne répond rien."""
        result = self.run(*args)
        if result.returncode != 0:
            return None
        return result.stdout.strip() or None


def check_commits_present(repo: Repository, pulls: list[OpenPullRequest]) -> None:
    """Refuse (`StackCheckError`) si le dernier commit d'une PR manque sur ce
    poste : une seule commande dans le cas courant, puis PR par PR pour nommer
    celle qui manque."""
    heads = [pull.head for pull in pulls]
    if not heads or repo.run("rev-list", "--no-walk", *heads).returncode == 0:
        return
    for pull in pulls:
        if repo.run("cat-file", "-e", f"{pull.head}^{{commit}}").returncode != 0:
            raise StackCheckError(
                f"Le dernier commit de la {pull.name} est absent de ce poste : "
                "lancer `git fetch`, puis relancer."
            )
    raise StackCheckError("Git n'a pas pu lire les derniers commits des PR ouvertes.")


def missing_archives_message(missing: list[OpenPullRequest]) -> str:
    """Début commun des messages sur les archives absentes d'une branche ;
    chaque appelant ajoute ce qu'il en conclut."""
    return (
        "Des conversations archivées ou des jetons comptés sont sur d'autres PR "
        "ouvertes, absents de cette branche : "
        + ", ".join(pull.name for pull in missing)
        + "."
    )


def archives_missing_from(
    repo: Repository, pulls: list[OpenPullRequest], target: str
) -> list[OpenPullRequest]:
    """PR de `pulls` dont la branche a des commits sur `ARCHIVE_PATHS` absents
    de `target`. Les derniers commits des PR sont déjà présents sur le poste
    (`check_commits_present`).

    `target` est `HEAD` ou un nom complet déjà vérifié (`refs/heads/<branche>`) :
    il est passé à Git tel quel."""
    if not pulls:
        return []
    # Cas courant, en une seule commande (un appel à Git par PR prenait une
    # dizaine de secondes sous Windows avec 60 PR) : aucun commit sur ces
    # dossiers n'est absent de `target`. Sinon, on cherche PR par PR lesquelles.
    anywhere = repo.run(
        "rev-list", f"^{target}", *(pull.head for pull in pulls), "--", *ARCHIVE_PATHS
    )
    if anywhere.returncode == 0 and not anywhere.stdout.strip():
        return []
    missing: list[OpenPullRequest] = []
    for pull in pulls:
        log = repo.run(
            "log", "--format=%H", f"{target}..{pull.head}", "--", *ARCHIVE_PATHS
        )
        if log.returncode != 0:
            raise StackCheckError(
                f"Git n'a pas pu comparer cette branche à la PR #{pull.number}."
            )
        if log.stdout.strip():
            missing.append(pull)
    return missing


def check_archive_target(start: Path) -> None:
    """Refuse (`StackCheckError`) d'écrire des archives ou des comptages dans le
    dépôt de `start` si une PR ouverte en porte que la branche ouverte n'a pas.

    Le message nomme ces PR : archiver sur une branche qui les contient, en
    pratique celle du haut de la pile. Il finit toujours par « Rien n'a été
    écrit » : c'est le seul appelant des fonctions communes qui écrit.
    """
    try:
        pulls = open_pull_requests(start)
        if not pulls:
            return
        repo = Repository(start)
        check_commits_present(repo, pulls)
        missing = archives_missing_from(repo, pulls, "HEAD")
    except StackCheckError as error:
        raise StackCheckError(f"{error} {NOTHING_WRITTEN}") from error
    if missing:
        raise StackCheckError(
            f"{missing_archives_message(missing)} Écrire ici les réécrirait en "
            "arrière. Archiver sur une branche qui les contient (le haut de la "
            "pile : la PR qui ne sert de base à aucune autre). " + NOTHING_WRITTEN
        )
