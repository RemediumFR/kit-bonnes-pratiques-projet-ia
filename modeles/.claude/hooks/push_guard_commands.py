"""Envois, ouvertures, modifications et fusions de PR dans les commandes de
Claude (pour push_guard.py et pr_followup_guard.py).

`read_command` rend à la décision un seul résultat par commande : rien, fusion,
illisible, pas de forme simple, ou l'envoi ou l'ouverture de PR analysé. Elle
réunit deux lectures, sur les mots que rend push_guard_shell.py :

- `kinds_in` : ce qu'une commande fait vraiment (envoi, ouverture de PR,
  fusion), où que soit `git` ou `gh` dans la commande (`sudo`, `xargs`,
  `find -exec`… n'ont pas besoin d'être connus d'avance) ;
- `parse_simple` : l'envoi ou l'ouverture de PR d'une ligne de forme simple,
  analysé pour la décision (destination, options).

Les commandes ne sont jamais exécutées : seules des commandes Git en lecture
seule (branche active, destination d'un envoi) sont lancées pour les comprendre.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from hook_support import run_git
from push_guard_shell import Dialect, Unreadable, Word, simple_commands, simple_form


class Kind(Enum):
    """Ce que fait une commande, pour le garde-fou."""

    PUSH = "envoi"
    PR_CREATE = "ouverture de PR"
    MERGE = "fusion de PR"


# Options globales de Git suivies d'une valeur dans le mot suivant, et options
# sans valeur. Une autre option placée avant la sous-commande la rend incertaine :
# un `push` plus loin compte alors comme un envoi.
GIT_OPTIONS_WITH_VALUE = frozenset(
    {
        "-C",
        "-c",
        "--git-dir",
        "--work-tree",
        "--namespace",
        "--config-env",
        "--super-prefix",
        "--attr-source",
    }
)
GIT_OPTIONS_WITHOUT_VALUE = frozenset(
    {
        "-p",
        "-P",
        "--paginate",
        "--no-pager",
        "--bare",
        "--no-replace-objects",
        "--no-lazy-fetch",
        "--no-optional-locks",
        "--no-advice",
        "--literal-pathspecs",
        "--glob-pathspecs",
        "--noglob-pathspecs",
        "--icase-pathspecs",
        "-v",
        "--version",
        "-h",
        "--help",
    }
)


# `gh api` qui fusionne : `pulls/<n>/merge`, `merges`, mutation GraphQL
# `mergePullRequest`, `merge_method`… mais pas une simple lecture de `merged`.
API_MERGE = re.compile(r"(?i)merge(?!d)")


# Variables d'environnement admises devant un envoi de forme simple : elles ne
# changent ni le dépôt, ni la configuration de Git, ni la destination.
HARMLESS_VARIABLES = frozenset(
    {"GIT_TERMINAL_PROMPT", "GCM_INTERACTIVE", "GH_PROMPT_DISABLED", "NO_COLOR"}
)
VARIABLE = re.compile(r"(?P<name>[A-Z_]+)=[A-Za-z0-9_]*")


# Options de `git push` suivies d'une valeur dans le mot suivant.
PUSH_OPTIONS_WITH_VALUE = frozenset(
    {"--repo", "-o", "--push-option", "--receive-pack", "--exec"}
)


# Options de `gh pr create` suivies d'une valeur (court → long).
GH_CREATE_VALUE_OPTIONS = {
    "-B": "--base",
    "-H": "--head",
    "-l": "--label",
    "-t": "--title",
    "-b": "--body",
    "-F": "--body-file",
    "-r": "--reviewer",
    "-a": "--assignee",
    "-R": "--repo",
    "-m": "--milestone",
    "-p": "--project",
    "-T": "--template",
}


# --- Ce que fait une commande ---------------------------------------------------------


# Fin d'un mot faite de caractères de nom de programme.
PROGRAM = re.compile(r"[A-Za-z0-9_.-]+$")


def program_name(word: str) -> str:
    """Nom du programme : la dernière suite de caractères de nom du mot, en
    minuscules, sans `.exe`.

    Prudence : une seule règle pour un chemin (`/usr/bin/git`), une affectation
    PowerShell collée (`$out=git`), une accolade de tête (`{git`)…
    """
    match = PROGRAM.search(word)
    return match[0].lower().removesuffix(".exe") if match else ""


def kinds_in(words: list[str]) -> list[Kind]:
    """Envois, ouvertures et fusions de PR de la commande, partout où `git` ou
    `gh` y apparaît comme un mot."""
    found: list[Kind] = []
    for index, word in enumerate(words):
        program = program_name(word)
        if program == "git":
            kind = _git_kind(words[index + 1 :])
        elif program == "gh":
            kind = _gh_kind(words[index + 1 :])
        else:
            continue
        if kind is not None:
            found.append(kind)
    return found


def _git_kind(args: list[str]) -> Kind | None:
    index = 0
    while index < len(args) and args[index].startswith("-"):
        option = args[index]
        name, equal, value = option.partition("=")
        if name in GIT_OPTIONS_WITH_VALUE and not equal:
            value = args[index + 1] if index + 1 < len(args) else ""
            index += 2
        elif name in GIT_OPTIONS_WITHOUT_VALUE or equal:
            index += 1
        else:
            return Kind.PUSH if "push" in args[index:] else None
        if name in {"-c", "--config-env"} and "push" in value:
            # Alias ou réglage d'envoi (`-c alias.p='!git push …'`) : prudence.
            return Kind.PUSH
    if index < len(args) and args[index] == "push":
        return Kind.PUSH
    return None


def _gh_kind(args: list[str]) -> Kind | None:
    """`gh pr merge`, `gh pr create` (ou `new`), `gh api` qui fusionne."""
    words: list[str] = []  # mots hors options, `--repo <dépôt>` sauté
    unknown_option = False
    skip = False
    for arg in args:
        if skip:
            skip = False
        elif arg in {"-R", "--repo"}:
            skip = True
        elif arg.startswith("-"):
            unknown_option = unknown_option or len(words) < 2
        else:
            words.append(arg)
    if words[:1] == ["api"]:
        return Kind.MERGE if any(API_MERGE.search(arg) for arg in args) else None
    if len(words) < 2 or words[0] != "pr":
        return None
    # Une option inconnue avant l'action peut prendre une valeur : l'action
    # est alors cherchée parmi tous les mots qui suivent.
    actions = words[1:] if unknown_option else words[1:2]
    if "merge" in actions:
        return Kind.MERGE
    if "create" in actions or "new" in actions:
        return Kind.PR_CREATE
    return None


# --- Analyse d'une ligne de forme simple ----------------------------------------------


@dataclass
class Push:
    """Un `git push` de forme simple, analysé.

    `remote` : le dépôt nommé en argument. Un `--repo` reste dans `options`.
    `directory` : le dossier où Git est lancé, ou None si le garde-fou ne sait
    pas le situer (`join_directory`).
    """

    directory: Path | None
    remote: str | None
    refspecs: list[str]
    options: list[tuple[str, str | None]]


@dataclass
class PrCreate:
    """Un `gh pr create` de forme simple : options (nom long → valeurs) et
    arguments inattendus. `directory` : comme pour `Push`."""

    directory: Path | None
    options: dict[str, list[str]]
    others: list[str]


def parse_simple(words: list[Word], cwd: Path | None) -> Push | PrCreate | None:
    """L'envoi ou l'ouverture de PR d'une ligne de forme simple, ou None si elle
    n'en contient pas sous la forme exigée : `git` ou `gh` écrit tel quel, en
    tête (après des variables sans effet sur l'envoi), seules options globales
    `-C <dossier>` et `--no-pager`."""
    index = 0
    while index < len(words):
        variable = VARIABLE.fullmatch(words[index].raw)
        if variable is None or variable["name"] not in HARMLESS_VARIABLES:
            break
        index += 1
    rest = words[index:]
    program = rest[0].raw if rest else ""
    if program == "gh":
        if [word.raw for word in rest[1:3]] in (["pr", "create"], ["pr", "new"]):
            return _parse_pr_create([word.value for word in rest[3:]], cwd)
        return None
    if program != "git":
        return None
    directory = cwd
    position = 1
    while position < len(rest):
        if rest[position].raw == "--no-pager":
            position += 1
        elif rest[position].raw == "-C" and position + 1 < len(rest):
            directory = join_directory(directory, rest[position + 1].value)
            position += 2
        else:
            break
    if position < len(rest) and rest[position].raw == "push":
        return _parse_push([word.value for word in rest[position + 1 :]], directory)
    return None


def kind_of(action: Push | PrCreate) -> Kind:
    return Kind.PUSH if isinstance(action, Push) else Kind.PR_CREATE


# --- Lecture d'une commande, pour la décision -----------------------------------------


class Reading(Enum):
    """Ce qu'est une commande qui n'est pas un envoi ou une ouverture de PR de
    forme simple."""

    NOTHING = "ni envoi, ni ouverture de PR, ni fusion"
    MERGE = "fusion de PR"
    UNREADABLE = "illisible"
    NOT_SIMPLE = "envoi ou ouverture de PR hors de la forme simple"


def read_command(
    command: str, dialects: tuple[Dialect, ...], cwd: Path | None
) -> Push | PrCreate | Reading:
    """Ce que fait la commande, en un seul résultat.

    `dialects` : les shells qui peuvent la lire, au moins un. Chacun la lit
    seul, en entier (`_read_as`). `cwd` : le dossier où elle sera lancée, ou
    None si le garde-fou ne peut pas le savoir. Illisible pour l'un : illisible. Une fusion
    pour l'un : fusion.
    """
    try:
        results = [_read_as(command, dialect, cwd) for dialect in dialects]
    except Unreadable:
        return Reading.UNREADABLE
    if Reading.MERGE in results:
        return Reading.MERGE
    # Contrôle de sécurité : tous les shells doivent lire la même chose. Si
    # l'un lit autre chose que les autres (rien, une autre forme, un autre
    # envoi), l'envoi n'est pas accepté.
    first = results[0]
    if any(result != first for result in results):
        return Reading.NOT_SIMPLE
    return first


def _read_as(
    command: str, dialect: Dialect, cwd: Path | None
) -> Push | PrCreate | Reading:
    """La commande lue par un seul shell ; Unreadable s'il ne sait pas la lire."""
    kinds: list[Kind] = []
    for found in simple_commands(command, dialect):
        kept = kinds_in(found)
        kinds += kept
        if "" in found:
            # Un texte vide (`''`, `""`) est lu deux fois : passé au programme,
            # et non passé. Windows PowerShell 5.1 ne le passe pas (`git ''
            # push` est un envoi), PowerShell 7.3 et Bash le passent (`git -C
            # '' push` est un envoi), et `gh` saute lui-même un mot vide (`gh
            # pr "" merge` fusionne). Ce que l'autre lecture trouve en plus
            # compte aussi.
            dropped = kinds_in([word for word in found if word])
            if dropped != kept:
                kinds += dropped
    if Kind.MERGE in kinds:
        return Reading.MERGE
    if not kinds:
        return Reading.NOTHING
    # Un envoi ou une ouverture de PR : la ligne doit avoir la forme simple, et
    # la lecture large (`kinds`) n'y trouver que cette seule action.
    words = simple_form(command, dialect)
    action = parse_simple(words, cwd) if words is not None else None
    if action is None or kinds != [kind_of(action)]:
        return Reading.NOT_SIMPLE
    return action


def _parse_push(args: list[str], directory: Path | None) -> Push:
    options: list[tuple[str, str | None]] = []
    positionals: list[str] = []
    index = 0
    while index < len(args):
        word = args[index]
        index += 1
        if word == "--":
            positionals.extend(args[index:])
            break
        if word.startswith("--"):
            name, equal, value = word.partition("=")
            if not equal and name in PUSH_OPTIONS_WITH_VALUE and index < len(args):
                value = args[index]
                index += 1
                equal = "="
            options.append((name, value if equal else None))
        elif word.startswith("-o"):  # -o <option> ou -o<option>
            if word == "-o" and index < len(args):
                index += 1
            options.append(("-o", None))
        elif word.startswith("-") and len(word) > 1:
            options.extend((f"-{letter}", None) for letter in word[1:])
        else:
            positionals.append(word)
    remote = positionals[0] if positionals else None
    return Push(directory, remote, positionals[1:], options)


def _parse_pr_create(args: list[str], directory: Path | None) -> PrCreate:
    options: dict[str, list[str]] = {}
    others: list[str] = []
    long_with_value = set(GH_CREATE_VALUE_OPTIONS.values())
    index = 0
    while index < len(args):
        word = args[index]
        index += 1
        name, equal, value = word.partition("=")
        name = GH_CREATE_VALUE_OPTIONS.get(name, name)
        if name in long_with_value:
            if not equal:
                value = args[index] if index < len(args) else ""
                index += 1
            options.setdefault(name, []).append(value)
        elif word.startswith("-"):
            # Une valeur donnée à une option qui n'en attend pas en change le
            # sens (`--dry-run=false` ouvre une vraie PR) : elle garde son
            # écriture entière, et n'est pas prise pour l'option seule.
            options.setdefault(word if equal else name, [])
        else:
            others.append(word)
    return PrCreate(directory, options, others)


# --- Outils qui lancent des commandes ------------------------------------------------


# Outils dont la commande est analysée, et le shell qui la lit. Monitor et le
# terminal de l'application lancent aussi des commandes, sans dire dans quel
# shell : elles sont lues des deux façons. La fusion automatique a son outil.
TERMINAL_TOOL = "mcp__terminal__run_in_terminal"
SHELL_TOOLS: dict[str, tuple[Dialect, ...]] = {
    "Bash": ("bash",),
    "PowerShell": ("powershell",),
    "Monitor": ("bash", "powershell"),
    TERMINAL_TOOL: ("bash", "powershell"),
}


def command_directory(
    tool_name: str, tool_input: dict[str, Any], cwd: Path
) -> Path | None:
    """Dossier où la commande sera lancée, ou None si le garde-fou ne peut pas
    le savoir.

    Le terminal de l'application a son propre dossier, pas celui de la session :
    `cwd` de l'outil pour un nouvel onglet ; pour un onglet réutilisé
    (`tab_id`), celui où ses commandes précédentes l'ont laissé, inconnu d'ici.
    Seul un `cwd` écrit en chemin complet est cru : l'application complète
    elle-même les autres (`~`, chemin relatif, absent).
    """
    if tool_name != TERMINAL_TOOL:
        return cwd
    start = tool_input.get("cwd")
    if tool_input.get("tab_id") is not None or not isinstance(start, str):
        return None
    return Path(start) if Path(start).is_absolute() else None


# --- Modification d'une PR (`gh pr edit`) --------------------------------------------


# Options de `gh pr edit` suivies d'une valeur (`gh pr edit --help`, version
# 2.x) : leur valeur n'est jamais prise pour le numéro de la PR.
GH_EDIT_VALUE_OPTIONS = frozenset(
    {
        "-t",
        "--title",
        "-b",
        "--body",
        "-F",
        "--body-file",
        "-B",
        "--base",
        "-m",
        "--milestone",
        "-R",
        "--repo",
        "--add-label",
        "--remove-label",
        "--add-reviewer",
        "--remove-reviewer",
        "--add-assignee",
        "--remove-assignee",
        "--add-project",
        "--remove-project",
    }
)

# Adresse d'une PR (`…/pull/42`), en argument ou dans une sortie de `gh`.
PR_URL = re.compile(r"/pull/(?P<number>\d+)\b")
PR_NUMBER = re.compile(r"\d+")


@dataclass(frozen=True)
class PrEdit:
    """Un `gh pr edit` : numéro de la PR (None s'il n'est pas écrit) et
    étiquettes retirées (`--remove-label`, valeurs brutes)."""

    number: int | None
    removed_labels: tuple[str, ...]


def read_pr_edit(command: str, dialects: tuple[Dialect, ...]) -> PrEdit | None:
    """Le `gh pr edit` de la commande, sous toute forme que le shell sait lire
    (la description passe souvent par des options variées), ou None.

    `gh` est reconnu comme le lecteur des envois le reconnaît (`program_name` :
    `gh.exe`, chemin complet). Chaque shell possible lit la commande ; s'ils
    ne lisent pas la même chose, ou si aucun ne sait la lire : None (le
    garde-fou des envois rattrape alors le passage par l'étiquette lue sur
    GitHub).
    """
    # Même règle que read_command : un shell qui ne sait pas lire, ou deux
    # lectures différentes, et rien n'est retenu. `dialects` n'est jamais vide.
    try:
        readings = [_read_pr_edit_as(command, dialect) for dialect in dialects]
    except Unreadable:
        return None
    first = readings[0]
    return first if all(reading == first for reading in readings) else None


def _read_pr_edit_as(command: str, dialect: Dialect) -> PrEdit | None:
    """Le seul `gh pr edit` de la commande lue par un shell, ou None."""
    edits = [
        _parse_pr_edit(words[3:])
        for words in simple_commands(command, dialect)
        if len(words) >= 3
        and program_name(words[0]) == "gh"
        and words[1:3] == ["pr", "edit"]
    ]
    return edits[0] if len(edits) == 1 else None


def _parse_pr_edit(args: list[str]) -> PrEdit:
    number: int | None = None
    removed: list[str] = []
    index = 0
    while index < len(args):
        word = args[index]
        index += 1
        name, equal, value = word.partition("=")
        if name in GH_EDIT_VALUE_OPTIONS:
            if not equal:
                value = args[index] if index < len(args) else ""
                index += 1
            if name == "--remove-label":
                removed.append(value)
        elif word.startswith("-") or number is not None:
            continue
        elif PR_NUMBER.fullmatch(word):
            number = int(word)
        elif found := PR_URL.search(word):
            number = int(found["number"])
    return PrEdit(number, tuple(removed))


# --- Destination d'un envoi -----------------------------------------------------------


def active_branch(directory: Path | None) -> str | None:
    """Branche active du dossier, ou None si le garde-fou ne sait pas la lire :
    dossier inconnu de lui ou introuvable, hors d'un dépôt, hors d'une branche.

    Lue sous son nom complet (`refs/heads/main`) : le nom court devient
    `heads/main` quand une étiquette s'appelle aussi `main`, et ne serait plus
    reconnu (seconde revue de sécurité).
    """
    if directory is None:
        return None
    full_name = run_git(directory, "symbolic-ref", "--quiet", "HEAD")
    return full_name.removeprefix("refs/heads/") if full_name else None


def head_of(create: PrCreate) -> str | None:
    """Branche de la PR : `--head`, sinon la branche active (None : illisible).

    Partagée par push_guard.py (mode boosté) et pr_followup_guard.py (suite de
    l'ouverture) : la même règle désigne la branche suivie et la branche
    contrôlée.
    """
    heads = create.options.get("--head")
    return heads[-1] if heads else active_branch(create.directory)


def push_target(directory: Path | None) -> str | None:
    """Où irait un `git push` sans argument (« origin/main »), ou None."""
    if directory is None:
        return None
    return run_git(
        directory, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{push}"
    )


def join_directory(directory: Path | None, raw: str) -> Path | None:
    """Dossier désigné par `git -C`, relatif ou absolu, ou None si le garde-fou
    ne sait pas le situer.

    Sous Windows, Git Bash écrit `/c/Users/...` pour `C:\\Users\\...` : Python
    lirait sinon `C:\\c\\Users\\...`. Dossiers inconnus : `~/…`, que Bash
    remplace par le dossier personnel, et sous Windows un autre chemin `/…`,
    que Git Bash remplace par un dossier de son installation. Le garde-fou y
    lirait la branche d'un autre dossier (revue de sécurité).
    """
    if raw.startswith("~"):
        return None
    if sys.platform == "win32" and raw.startswith("/"):
        drive = re.match(r"/([A-Za-z])(?:/|$)(.*)", raw)
        if drive is None:
            return None
        raw = f"{drive[1]}:/{drive[2]}"
    if Path(raw).is_absolute():
        return Path(raw)
    return None if directory is None else directory / raw


def _split_refspec(refspec: str) -> tuple[str | None, str]:
    """Un refspec découpé une seule fois, pour `destination` et `source` :
    (commit envoyé tel qu'écrit, ou None pour la branche locale du même nom ;
    destination telle qu'écrite). `src:dst` → (src, dst) ; `dst`, `+dst`,
    `:dst` → (None, dst) ; `src:` → (None, src)."""
    src, colon, target = refspec.removeprefix("+").partition(":")
    if not colon or not target:
        return None, src
    return (src or None), target


def _is_head(name: str) -> bool:
    """`HEAD` ou `@`, sans casse : sous Windows et macOS, Git lit `head`
    comme `HEAD`."""
    return name.upper() in {"HEAD", "@"}


def destination(refspec: str, directory: Path | None) -> str | None:
    """Branche visée par un refspec (`src:dst`, `+dst`, `:dst`, `HEAD`), ou None
    si elle dépend de la branche active et que celle-ci est illisible."""
    _, target = _split_refspec(refspec)
    if _is_head(target):
        return active_branch(directory)
    # Git complète `heads/main` en `refs/heads/main`.
    return target.removeprefix("refs/").removeprefix("heads/")


def destinations(push: Push) -> list[str | None]:
    """Branches visées ; sans refspec, la branche active (même nom, réglage
    `push.default` de Git par défaut). None : une destination dépend de la
    branche active, que le garde-fou ne sait pas lire."""
    if not push.refspecs:
        return [active_branch(push.directory)]
    return [destination(refspec, push.directory) for refspec in push.refspecs]


def source(refspec: str) -> str | None:
    """Commit envoyé par un refspec, tel qu'écrit : `src` de `src:dst`, `HEAD`
    pour `HEAD:dst` ou `@:dst` ; None quand c'est la branche locale du même
    nom que la destination (`dst` seul, `:dst`)."""
    src, _ = _split_refspec(refspec)
    if src is None:
        return None
    # `HEAD` écrit en entier : il apparaît tel quel dans un message de refus.
    return "HEAD" if _is_head(src) else src


def sources(push: Push) -> list[str | None]:
    """Commits envoyés, dans l'ordre de `destinations` (même longueur, même
    découpage par `_split_refspec`)."""
    if not push.refspecs:
        return [None]
    return [source(refspec) for refspec in push.refspecs]
