"""Liste des skills des dépôts gérés, affichée au démarrage de l'accueil.

Lancé au démarrage de chaque conversation de l'accueil (hook `SessionStart` de
`.claude/settings.json`) : Claude Code ajoute son texte au contexte de Claude,
qui sait ainsi quels skills lire avant un plan qui touche un dépôt (`CLAUDE.md`,
« Règles »). Il ne modifie rien, n'utilise pas le réseau et ne bloque pas le
démarrage : toute erreur devient une ligne de texte, et Git a un délai maximal.

Les dépôts gérés sont les dossiers des règles `Read(<dossier>/**)` de
`.claude/settings.json`. Pour chacun, une ligne : le nombre de skills
(`.claude/skills/<nom>/SKILL.md`), le modèle de leur chemin et leurs noms ; rien
de leur contenu. Seuls les noms au format d'un skill sont affichés ; les autres
sont comptés (« 1 nom hors format, non affiché »). Les skills sont ceux du dossier tel qu'il est, sur sa branche en
cours. Deux marques : `(DEPOT.md)` après un skill qui a des consignes propres au
dépôt, `(.claude/kit.toml présent)` pour un dépôt qui a ses paramètres.

Le kit se reconnaît à son dossier `modeles/.claude/skills`. Ses skills modèles
sont listés par Git sur `origin/main`, ou sur `main` si `origin/main` n'existe
pas, car son dossier montre la branche en cours, qui peut être en retard. La
ligne nomme la référence lue.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_SETTINGS = Path(__file__).resolve().parents[1] / ".claude" / "settings.json"

READ_RULE = re.compile(r"^Read\((.+)/\*\*\)$")
DRIVE = re.compile(r"^//([A-Za-z])/(.*)$")
KIT_SKILLS = "modeles/.claude/skills"
GIT_TIMEOUT = 5  # secondes, par commande Git

HEAD = (
    "Skills des dépôts gérés : avant un plan qui touche un dépôt, lire ceux que "
    "le plan concerne (CLAUDE.md, « Règles »)."
)
NO_FOLDER = (
    "Skills des dépôts gérés : aucun dossier dans les règles Read de "
    ".claude/settings.json."
)
TOML_MARK = " (.claude/kit.toml présent)"
# Nom d'un skill : un nom de dossier vient du dépôt et entre dans le contexte de
# chaque conversation de l'accueil. Seuls les noms à ce format sont affichés ;
# les autres sont comptés, jamais recopiés (revue de sécurité de la pile).
SKILL_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")


def shown_names(names: list[str]) -> tuple[list[str], str]:
    """Les noms au format d'un skill, et la fin de ligne qui compte les autres
    (vide s'il n'y en a pas)."""
    kept = [name for name in names if SKILL_NAME.fullmatch(name)]
    hidden = len(names) - len(kept)
    if hidden == 0:
        return kept, ""
    if hidden == 1:
        return kept, " ; 1 nom hors format, non affiché"
    return kept, f" ; {hidden} noms hors format, non affichés"


class SkillsError(Exception):
    """Le kit ne se lit pas par Git : commande refusée, pas de `main`."""


class GitUnavailable(SkillsError):
    """Git est absent ou ne répond pas : inutile d'essayer une autre commande."""


def clean(text: object) -> str:
    """Texte sur une seule ligne : un nom ne peut pas en ajouter au contexte."""
    return "".join(char if char.isprintable() else "?" for char in str(text))


def folder_of(rule: str) -> Path | None:
    """Dossier d'une règle `Read(<dossier>/**)` ; None pour toute autre règle."""
    match = READ_RULE.match(rule)
    if not match:
        return None
    text = match.group(1)
    drive = DRIVE.match(text)
    if drive and os.name == "nt":
        return Path(f"{drive.group(1).upper()}:/{drive.group(2)}")
    if text.startswith("//"):
        return Path(text[1:])
    if text.startswith("~/"):
        return Path(os.path.expanduser(text))
    return None


def managed_folders(settings: Path) -> list[Path]:
    data = json.loads(settings.read_text(encoding="utf-8"))
    permissions = data.get("permissions") if isinstance(data, dict) else None
    rules = permissions.get("allow") if isinstance(permissions, dict) else None
    rules = rules if isinstance(rules, list) else []
    folders = [folder_of(rule) for rule in rules if isinstance(rule, str)]
    return [folder for folder in folders if folder is not None]


def git(repo: Path, *args: str, timeout: float = GIT_TIMEOUT) -> bytes:
    """Sortie d'une commande Git dans `repo`, en octets ; `SkillsError` sinon
    (`GitUnavailable` si Git est absent ou ne répond pas dans `timeout`
    secondes). Sert aussi à `compter_jetons.py`, avec un délai plus long."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise GitUnavailable("Git ne répond pas") from error
    except OSError as error:
        raise GitUnavailable("Git introuvable") from error
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip().splitlines()
        raise SkillsError(message[0] if message else f"git {args[0]} a échoué")
    return result.stdout


def main_ref(repo: Path, timeout: float = GIT_TIMEOUT) -> str:
    """`origin/main` s'il existe, sinon `main` : le dossier du kit montre la
    branche en cours, qui peut être en retard."""
    for ref in ("origin/main", "main"):
        try:
            git(
                repo,
                "rev-parse",
                "--verify",
                "--quiet",
                f"{ref}^{{commit}}",
                timeout=timeout,
            )
        except GitUnavailable:
            raise
        except SkillsError:
            continue
        return ref
    raise SkillsError("ni origin/main ni main")


def local_line(folder: Path) -> str:
    """Ligne d'un dépôt : skills lus dans son dossier."""
    skills = folder / ".claude" / "skills"
    mark = TOML_MARK if (folder / ".claude" / "kit.toml").is_file() else ""
    found = [
        item.name
        for item in (sorted(skills.iterdir()) if skills.is_dir() else [])
        if (item / "SKILL.md").is_file()
    ]
    kept, hidden = shown_names(found)
    names = [
        name + (" (DEPOT.md)" if (skills / name / "DEPOT.md").is_file() else "")
        for name in kept
    ]
    if not names:
        return f"- {folder.name} : aucun skill{mark}{hidden}."
    count = "1 skill" if len(names) == 1 else f"{len(names)} skills"
    pattern = skills / "<nom>" / "SKILL.md"
    return f"- {folder.name} : {count}{mark}, {pattern} : {', '.join(names)}{hidden}."


def kit_line(folder: Path) -> str:
    """Ligne du kit : skills modèles lus sur `main`, par Git."""
    try:
        ref = main_ref(folder)
        sha = git(folder, "rev-parse", "--short", ref).decode("utf-8", "replace")
        sha = sha.strip()
        listing = git(
            folder, "ls-tree", "-r", "-z", "--name-only", ref, KIT_SKILLS
        ).decode("utf-8", "replace")
    except SkillsError as error:
        return f"- {folder.name} : skills modèles illisibles ({error})."
    depth = KIT_SKILLS.count("/") + 3
    names, hidden = shown_names(
        sorted(
            parts[-2]
            for parts in (name.split("/") for name in listing.split("\0"))
            if len(parts) == depth and parts[-1] == "SKILL.md"
        )
    )
    if not names:
        return f"- {folder.name} : aucun skill modèle sur {ref} ({sha}){hidden}."
    count = "1 skill modèle" if len(names) == 1 else f"{len(names)} skills modèles"
    command = f'git -C "{folder}" show {ref}:{KIT_SKILLS}/<nom>/SKILL.md'
    return (
        f"- {folder.name} : {count} sur {ref} ({sha}), {command} : "
        f"{', '.join(names)}{hidden}."
    )


def line_of(folder: Path) -> str:
    try:
        if not folder.is_dir():
            return f"- {folder.name} : dossier absent ({folder})."
        if (folder / KIT_SKILLS).is_dir():
            return kit_line(folder)
        return local_line(folder)
    except OSError as error:
        return f"- {folder.name} : illisible ({error})."


def report(settings: Path) -> list[str]:
    folders = managed_folders(settings)
    if not folders:
        return [NO_FOLDER]
    return [HEAD, *(clean(line_of(folder)) for folder in folders)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--settings", type=Path, default=DEFAULT_SETTINGS)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        print("\n".join(report(args.settings)))
    # Un hook de démarrage ne doit jamais échouer : toute erreur devient une ligne.
    except Exception as error:  # noqa: BLE001
        print(f"Skills des dépôts gérés : liste impossible ({clean(error)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
