"""Trouve les dossiers où Claude Code range les conversations de ce dépôt.

Claude Code range les conversations d'un poste dans
~/.claude/projects/<dossier>/, un dossier par endroit où elles ont été lancées.
Ce module retrouve ceux du dépôt principal et de toutes ses copies de travail
(worktrees), et écarte ceux d'un autre projet au nom voisin.

Utilisé par l'export des conversations (export_conversations.py) et par le
comptage des jetons (count_tokens.py).

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path


def run_git(start: Path, *args: str) -> str:
    """Lance Git dans le dossier `start` et rend ce qu'il affiche.

    `args` ne reçoit que des arguments écrits en dur par les fonctions de ce
    fichier : jamais une valeur lue dans un fichier ou saisie.
    """
    git = shutil.which("git")
    # Sous Windows, un programme du dossier courant passe avant ceux du poste :
    # un chemin incomplet désigne un « git » posé là, qu'on ne lance pas.
    if git is None or not Path(git).is_absolute():
        raise RuntimeError("Git est introuvable sur ce poste.")
    # Programme du poste, arguments fixes (voir la docstring), sans shell ;
    # `start` suit `-C`, que Git lit toujours comme un dossier : aucune saisie
    # extérieure ne peut modifier la commande (règle ruff S603 levée pour cette
    # ligne).
    result = subprocess.run(  # noqa: S603
        [git, "-C", str(start), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"{start} n'est pas dans un dépôt Git : {result.stderr.strip()}"
        )
    return result.stdout


def worktree_roots(start: Path) -> list[Path]:
    """Racines du dépôt principal (la première) et de ses copies de travail
    (worktrees) connues de Git, où qu'elles soient rangées.

    Une copie de travail a sa propre racine mais partage le dépôt principal :
    Git les liste toutes, que `start` soit dans le dépôt principal ou dans une
    copie. `-z` sépare les lignes par un caractère nul : un chemin qui contient
    un séparateur de ligne reste entier.
    """
    listing = run_git(start, "worktree", "list", "--porcelain", "-z")
    return [
        Path(line.removeprefix("worktree ")).resolve()
        for line in listing.split("\0")
        if line.startswith("worktree ")
    ]


def claude_folder_name(path: Path) -> str:
    """Nom du dossier où Claude Code range les conversations lancées dans `path` :
    chaque caractère autre qu'une lettre ou un chiffre du chemin devient « - ».

    En minuscules, pour comparer sans tenir compte de la casse : Windows ne la
    distingue pas dans les noms de dossiers.
    """
    return re.sub(r"[^A-Za-z0-9]", "-", str(path)).lower()


def launch_folder(conversations: Path) -> Path | None:
    """Dossier où ont été lancées les conversations rangées dans `conversations`,
    lu dans la première conversation qui le dit (champ `cwd`)."""
    for path in sorted(conversations.glob("*.jsonl")):
        with path.open(encoding="utf-8", errors="replace") as handle:
            for raw in handle:
                try:
                    entry = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if isinstance(entry, dict) and isinstance(entry.get("cwd"), str):
                    return Path(entry["cwd"])
    return None


def is_inside(folder: Path, roots: list[Path]) -> bool:
    """Vrai si `folder` est l'une des racines `roots` ou se trouve dans l'une
    d'elles, sans tenir compte de la casse (Windows)."""
    lowered = Path(str(folder.resolve()).lower())
    return any(lowered.is_relative_to(Path(str(root).lower())) for root in roots)


def default_source_dirs(start: Path) -> list[Path]:
    """Dossiers où Claude Code range les conversations de ce dépôt.

    Sont lus, que le script soit lancé du dossier principal ou d'une copie de
    travail (worktree) :
    - le dossier du dépôt principal et celui de chaque copie de travail connue de
      Git, au nom exact ;
    - les dossiers des copies rangées dans `.claude/worktrees/`, même supprimées
      depuis : leur nom commence par celui du dépôt suivi de
      « --claude-worktrees- » ;
    - un dossier au nom voisin (celui du dépôt ou d'une copie, suivi de « - »)
      seulement si ses conversations ont été lancées dans le dépôt : c'est une
      conversation lancée depuis un sous-dossier (`projet/frontend`).

    Le nom seul ne suffit pas pour ce dernier cas : le sous-dossier
    `projet/frontend` et un autre projet `projet-frontend` ont le même
    nom de dossier. Les conversations de cet autre projet n'ont rien à faire dans
    l'archive (relevé par une revue de sécurité) : on lit donc, dans
    la conversation elle-même, le dossier où elle a été lancée.
    """
    roots = worktree_roots(start)
    if not roots:
        raise RuntimeError(f"{start} n'est pas dans un dépôt Git.")
    known_names = {claude_folder_name(root) for root in roots}
    worktrees_prefix = f"{claude_folder_name(roots[0])}--claude-worktrees-"
    projects = Path.home() / ".claude" / "projects"
    if not projects.is_dir():
        return []

    def belongs(folder: Path) -> bool:
        name = folder.name.lower()
        if name in known_names or name.startswith(worktrees_prefix):
            return True
        if not any(name.startswith(f"{known}-") for known in known_names):
            return False
        launched_in = launch_folder(folder)
        return launched_in is not None and is_inside(launched_in, roots)

    return sorted(
        folder for folder in projects.iterdir() if folder.is_dir() and belongs(folder)
    )
