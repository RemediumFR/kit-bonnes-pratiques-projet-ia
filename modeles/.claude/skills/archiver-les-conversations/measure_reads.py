"""Mesure ce que les conversations Claude Code du dépôt lisent, et à quel moment.

Pour chaque document, skill ou fichier : combien de fois il est chargé ou lu, en
entier ou en partie, avant ou après la première modification de fichier, et
combien de jetons il fait relire ensuite (sa taille multipliée par le nombre de
réponses qui le suivent dans la conversation). Trois rapports :

- `lectures` : ce qui est chargé d'office (CLAUDE.md, imports, mémoire, liste des
  skills), les skills appelés, les documents lus ;
- `contexte` : la taille du chargement de départ, ce qui est relu ensuite, les
  documents lus pour s'informer ou pour être modifiés, la façon de les lire ;
- `skills` : le skill attendu a-t-il été ouvert quand la conversation modifiait
  un modèle, une migration, des tests ou du code backend ? Et le `DEPOT.md` de
  chaque skill ouvert (consignes propres au dépôt, à l'essai) a-t-il été lu ?

Les dossiers du code backend sont ceux de `projet.dossiers_code` dans
`.claude/kit.toml` (kit_values.py), `backend` sans ce fichier.

Méthode de l'audit qui s'en sert : `docs/consommation-ia/modele-audit.md`, qui dit
aussi quand refaire la mesure (`--since`, pour ne lire que les conversations
récentes).

N'affiche que des chemins du dépôt et des nombres, jamais le contenu d'une
conversation : un fichier hors du dépôt n'est désigné que par sa catégorie. Les
jetons des documents sont estimés (octets UTF-8 divisés par 4) ; ceux du
contexte sont mesurés (bloc `usage` de chaque réponse).

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier), section 5.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from conversation_folders import default_source_dirs, worktree_roots
from kit_values import KIT_CODE_FOLDERS, load_kit_values
from usage_files import OUTSIDE_REPOSITORY

# Outils qui modifient un fichier.
EDIT_TOOLS = frozenset({"Edit", "Write", "NotebookEdit", "MultiEdit"})
# Une commande qui lit un document : un de ces mots, et un chemin de document.
READ_VERBS = re.compile(r"\b(cat|sed|head|tail|git show|Get-Content|awk|less|type)\b")
DOC_PATH = re.compile(
    r"(CLAUDE\.md|docs/[\w./-]+?\.md|\.claude/skills/[\w-]+/(?:SKILL|DEPOT)\.md)"
)
# Estimation grossière, la même que celle de l'audit (modele-audit.md).
BYTES_PER_TOKEN = 4

# Sortes de chargement ou de lecture que la mesure distingue (voir `_Reader`).
EventKind = Literal[
    "instructions",  # CLAUDE.md, ses imports et la mémoire, chargés d'office
    "edited",  # extrait d'un fichier modifié, renvoyé par Claude Code
    "skill_listing",  # liste des skills
    "mcp",  # consignes des connecteurs
    "hook",  # texte ajouté par un hook
    "skill",  # skill appelé par l'outil Skill
    "read",  # fichier lu par l'outil Read
    "read_cmd",  # document lu par une commande (sed, git show…)
    "grep",  # recherche (Grep, Glob)
]

# Consignes propres au dépôt d'un skill (`.claude/skills/<nom>/DEPOT.md`).
DEPOT_CATEGORY = "consignes du dépôt (DEPOT.md)"
DEPOT_FILE = "DEPOT.md"
# Catégories des documents (docs/, CLAUDE.md, skills lus comme fichiers, leurs
# consignes du dépôt).
DOCUMENTS = frozenset({"docs", "CLAUDE.md", "skill (lu comme fichier)", DEPOT_CATEGORY})
# Dossier des skills du dépôt : ce skill est l'un d'eux.
SKILLS_DIR = Path(__file__).resolve().parents[1]
# Lectures de fichier : par l'outil Read, ou par une commande (sed, git show…).
READ_KINDS: frozenset[EventKind] = frozenset({"read", "read_cmd"})
# Même mention que dans les comptages de jetons (usage_files.py).
OUTSIDE = OUTSIDE_REPOSITORY
SCRATCH = "(copie temporaire)"
MEMORY = "(mémoire)"
# Nom de skill (du dépôt, ou d'un plugin : `plugin:skill`) ; un autre texte passé
# à l'outil Skill n'est pas affiché, il pourrait dire n'importe quoi.
SKILL_NAME = re.compile(r"[a-z0-9:-]{1,64}")
UNKNOWN_SKILL = "(nom de skill illisible)"


def estimate_tokens(text: str) -> int:
    """Jetons estimés d'un texte : octets UTF-8 divisés par 4."""
    return len(text.encode("utf-8")) // BYTES_PER_TOKEN


def relative_path(path: str, roots: Sequence[str] = ()) -> str:
    """Chemin relatif au dépôt, sans le préfixe d'une copie de travail.

    `roots` : dossiers du dépôt sur ce poste (principal et copies de travail),
    en écriture `C:/…`. Un fichier hors du dépôt n'est désigné que par sa
    catégorie : son nom pourrait dire quelque chose d'un dossier personnel.
    """
    posix = path.replace("\\", "/")
    # Par le nom du dossier, et non par la liste de Git : une copie de travail
    # supprimée depuis n'y figure plus, mais ses conversations restent.
    found = re.search(r"/\.claude/worktrees/[^/]+/(.*)$", posix)
    if found:
        return found.group(1)
    if "/scratchpad/" in posix:
        return SCRATCH
    if "/.claude/projects/" in posix and "/memory/" in posix:
        return MEMORY
    # Sous Windows, la casse d'un chemin ne compte pas.
    for root in roots:
        for prefix in _root_prefixes(root):
            if posix.lower().startswith(prefix.lower()):
                return posix[len(prefix) :]
    # `./docs/…`, écrit depuis la racine du dépôt (chemin cité dans une commande).
    posix = re.sub(r"^(?:\./)+", "", posix)
    relative = not posix.startswith("/") and ":" not in posix
    if relative and ".." not in posix.split("/"):
        return posix  # déjà relatif au dépôt (chemin cité dans une commande)
    return OUTSIDE


def _root_prefixes(root: str) -> list[str]:
    """Écritures du dossier `root`, suivi d'une `/` : `C:/Users/…`, et celle de
    Git Bash, `/c/Users/…`."""
    root = root.replace("\\", "/").rstrip("/")
    prefixes = [root + "/"]
    if re.match(r"[A-Za-z]:/", root):
        prefixes.append(f"/{root[0].lower()}{root[2:]}/")
    return prefixes


# Caractères qui séparent deux mots d'une commande, hors guillemets.
WORD_END = frozenset(" \t\n\"'`=(<>|;,")


def _open_quote(text: str) -> int | None:
    """Position qui suit le guillemet encore ouvert à la fin de `text`, sinon
    None. Lu de gauche à droite : une apostrophe entre guillemets doubles
    (`-m "l'archive"`) n'ouvre rien."""
    quote, opened = "", 0
    for index, char in enumerate(text):
        if not quote and char in "\"'":
            quote, opened = char, index + 1
        elif char == quote:
            quote = ""
    return opened if quote else None


def command_document(
    command: str, start: int, document: str, roots: Sequence[str] = ()
) -> str | None:
    """Document cité dans une commande (`document`, trouvé par `DOC_PATH` à la
    position `start` de `command`, écrite avec des `/`), rendu comme un chemin lu
    par l'outil Read : par `relative_path`, avec tout ce qui le précède dans son
    mot. Un fichier hors du dépôt n'est ainsi désigné que par sa catégorie.

    None : la correspondance n'est que la fin d'un autre nom (`mydocs/…`).
    """
    before = command[:start]
    # Un chemin complet entre guillemets commence au guillemet ouvert : la
    # racine du dépôt peut contenir une espace (`"C:/Users/Prénom Nom/…"`). Sinon,
    # le document cité seul dans un texte (`bash -c "cat docs/…"`) commence
    # au dernier séparateur, comme hors guillemets.
    opened = _open_quote(before)
    if opened is not None and before.endswith("/"):
        word = before[opened:]
    else:
        word = before[max(before.rfind(char) for char in WORD_END) + 1 :]
    # `git show ref:chemin` : le chemin suit les deux-points (sauf `C:/…`).
    colon = word.rfind(":")
    if colon > 1:
        word = word[colon + 1 :]
    if word and not word.endswith("/"):
        return None
    return relative_path(word + document, roots)


def category(relative: str) -> str:
    """Catégorie d'un chemin rendu par `relative_path`."""
    if relative.startswith("("):
        return relative
    if relative == "CLAUDE.md" or relative.endswith("/CLAUDE.md"):
        return "CLAUDE.md"
    if relative.startswith("docs/archives/"):
        return "docs/archives"
    if relative.startswith("docs/"):
        return "docs"
    if relative.startswith(".claude/skills/") and relative.endswith("SKILL.md"):
        return "skill (lu comme fichier)"
    if relative.startswith(".claude/skills/") and relative.endswith(f"/{DEPOT_FILE}"):
        return DEPOT_CATEGORY
    if relative.startswith(".claude/"):
        return ".claude (hooks, scripts…)"
    if relative.startswith("legacy/"):
        return "legacy"
    return "code et config"


def text_of(content: object) -> str:
    """Texte d'un contenu de message (chaîne, ou liste de blocs `text`)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            str(block.get("text", "")) for block in content if isinstance(block, dict)
        )
    return ""


@dataclass
class Event:
    """Un chargement ou une lecture dans une conversation."""

    kind: EventKind
    target: str
    tokens: int
    # Réponses de Claude déjà écrites dans la conversation à ce moment.
    answer_index: int
    partial: bool = False
    before_edit: bool = True
    # Numéro du morceau de conversation, entre deux résumés automatiques.
    segment: int = 0
    # Le fichier lu est modifié plus tard dans la même conversation.
    for_edit: bool = False


@dataclass(frozen=True)
class Output:
    """Un résultat d'outil ou une réponse de Claude, relus ensuite."""

    # Nom de l'outil, ou « réponses de Claude ».
    origin: str
    tokens: int
    # Mêmes sens que dans `Event`.
    answer_index: int
    segment: int


@dataclass
class Conversation:
    """Ce que la mesure retient d'un fichier de conversation."""

    events: list[Event] = field(default_factory=list)
    outputs: list[Output] = field(default_factory=list)
    answers: int = 0
    # Nombre de réponses écrites à chaque résumé automatique, dans l'ordre.
    segment_ends: list[int] = field(default_factory=list)
    context_total: int = 0
    first_context: int = 0
    started_at: datetime | None = None
    edited_files: set[str] = field(default_factory=set)


def _entries(path: Path) -> Iterable[dict[str, Any]]:
    """Lignes JSON du fichier de conversation ; une ligne illisible est sautée."""
    with path.open(encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                yield entry


def _timestamp(value: object) -> datetime | None:
    """Heure d'une ligne, avec son fuseau ; None si elle est illisible."""
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def _number(usage: dict[str, Any], key: str) -> int:
    value = usage.get(key, 0)
    # Un booléen est un int pour Python : écarté, comme dans count_tokens.py.
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(int(value), 0)


class _Reader:
    """Lit une conversation ligne à ligne et remplit une `Conversation`."""

    def __init__(self, include_sidechain: bool, roots: Sequence[str]) -> None:
        self.include_sidechain = include_sidechain
        self.roots = roots
        self.conversation = Conversation()
        self.seen_answers: set[str] = set()
        self.pending: dict[str, tuple[str, dict[str, Any]]] = {}
        self.edited = False
        self.segment = 0
        self.last_skill: str | None = None

    def event(
        self, kind: EventKind, target: str, tokens: int, partial: bool = False
    ) -> None:
        conversation = self.conversation
        conversation.events.append(
            Event(
                kind,
                target,
                tokens,
                conversation.answers,
                partial=partial,
                before_edit=not self.edited,
                segment=self.segment,
            )
        )

    def output(self, origin: str, tokens: int) -> None:
        """Un résultat d'outil ou une réponse de Claude, relus ensuite."""
        conversation = self.conversation
        conversation.outputs.append(
            Output(origin, tokens, conversation.answers, self.segment)
        )

    def read(self, entry: dict[str, Any]) -> None:
        if entry.get("isSidechain") and not self.include_sidechain:
            return
        conversation = self.conversation
        if conversation.started_at is None:
            conversation.started_at = _timestamp(entry.get("timestamp"))
        kind = entry.get("type")
        if kind == "system" and entry.get("subtype") == "compact_boundary":
            conversation.segment_ends.append(conversation.answers)
            self.segment += 1
        elif kind == "attachment":
            self.attachment(entry.get("attachment"))
        elif kind == "assistant":
            self.answer(entry)
        elif kind == "user":
            self.user(entry)

    def attachment(self, attachment: object) -> None:
        if not isinstance(attachment, dict):
            return
        kind = attachment.get("type")
        if kind == "instructions":
            for item in attachment.get("files") or []:
                if isinstance(item, dict):
                    path = relative_path(str(item.get("path", "?")), self.roots)
                    tokens = estimate_tokens(str(item.get("content", "")))
                    self.event("instructions", path, tokens)
        elif kind == "edited_text_file":
            tokens = estimate_tokens(str(attachment.get("snippet", "")))
            self.event("edited", "fichier modifié (extrait renvoyé)", tokens)
        elif kind == "skill_listing":
            tokens = estimate_tokens(str(attachment.get("content", "")))
            self.event("skill_listing", "liste des skills", tokens)
        elif kind == "mcp_instructions_delta":
            tokens = estimate_tokens(json.dumps(attachment, ensure_ascii=False))
            self.event("mcp", "consignes des connecteurs", tokens)
        elif kind == "hook_additional_context":
            tokens = estimate_tokens(text_of(attachment.get("content")))
            self.event("hook", "texte ajouté par un hook", tokens)

    def answer(self, entry: dict[str, Any]) -> None:
        conversation = self.conversation
        message = entry.get("message")
        message = message if isinstance(message, dict) else {}
        # Une réponse peut être écrite sur plusieurs lignes : comptée une fois.
        answer_id = str(message.get("id") or entry.get("uuid"))
        if answer_id not in self.seen_answers:
            self.seen_answers.add(answer_id)
            conversation.answers += 1
            usage = message.get("usage")
            usage = usage if isinstance(usage, dict) else {}
            context = sum(
                _number(usage, key)
                for key in (
                    "input_tokens",
                    "cache_read_input_tokens",
                    "cache_creation_input_tokens",
                )
            )
            conversation.context_total += context
            if conversation.answers == 1:
                conversation.first_context = context
            self.output("réponses de Claude", _number(usage, "output_tokens"))
        content = message.get("content")
        if not isinstance(content, list):
            return
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            name = str(block.get("name"))
            tool_input = block.get("input")
            tool_input = tool_input if isinstance(tool_input, dict) else {}
            if name in EDIT_TOOLS:
                self.edited = True
                path = relative_path(str(tool_input.get("file_path", "?")), self.roots)
                conversation.edited_files.add(path)
            self.pending[str(block.get("id"))] = (name, tool_input)

    def user(self, entry: dict[str, Any]) -> None:
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if entry.get("isMeta") and self.last_skill:
            # Le texte du skill arrive dans le message qui suit l'appel.
            self.event("skill", self.last_skill, estimate_tokens(text_of(content)))
            self.last_skill = None
            return
        if not isinstance(content, list):
            return
        for block in content:
            if isinstance(block, dict) and block.get("type") == "tool_result":
                self.tool_result(entry, block)

    def tool_result(self, entry: dict[str, Any], block: dict[str, Any]) -> None:
        name, tool_input = self.pending.pop(str(block.get("tool_use_id")), ("?", {}))
        tokens = estimate_tokens(text_of(block.get("content")))
        label = name
        if name.startswith("mcp__"):
            label = "mcp__" + name.split("__")[1][:12] + "…"
        self.output(label, tokens)
        if name == "Read":
            path = relative_path(str(tool_input.get("file_path", "?")), self.roots)
            self.event(
                "read",
                path,
                tokens,
                partial=_is_partial(entry, tool_input),
            )
        elif name == "Skill":
            name = str(tool_input.get("skill", ""))
            self.last_skill = name if SKILL_NAME.fullmatch(name) else UNKNOWN_SKILL
        elif name in ("Grep", "Glob"):
            self.event("grep", name, tokens)
        elif name in ("Bash", "PowerShell"):
            # Une barre oblique inverse, même doublée, devient une seule `/`.
            command = re.sub(r"[\\/]+", "/", str(tool_input.get("command", "")))
            found = (
                command_document(command, match.start(), match.group(), self.roots)
                for match in DOC_PATH.finditer(command)
            )
            documents = {document for document in found if document is not None}
            if documents and READ_VERBS.search(command):
                share = tokens // len(documents)
                for document in sorted(documents):
                    self.event("read_cmd", document, share, partial=True)


def _is_partial(entry: dict[str, Any], tool_input: dict[str, Any]) -> bool:
    """Lecture d'une partie seulement du fichier (`offset`, `limit`)."""
    partial = bool(tool_input.get("offset") or tool_input.get("limit"))
    result = entry.get("toolUseResult")
    read = result.get("file") if isinstance(result, dict) else None
    if isinstance(read, dict):
        lines, total = read.get("numLines"), read.get("totalLines")
        if isinstance(lines, int) and isinstance(total, int) and lines and total:
            partial = lines < total
    return partial


def parse_conversation(
    path: Path,
    include_sidechain: bool = False,
    roots: Sequence[str] = (),
    not_before: datetime | None = None,
) -> Conversation | None:
    """Lit un fichier de conversation. `include_sidechain` : garder les lignes
    d'un sous-agent (vrai pour les fichiers de sous-agents) ; `roots` : voir
    `relative_path`.

    `not_before` : rend None pour une conversation commencée avant, ou sans
    date lisible. La lecture s'arrête dès sa première date, sans lire la suite
    (fichiers de 20 Mo). C'est le seul endroit où la période est appliquée.
    """
    reader = _Reader(include_sidechain, roots)
    for entry in _entries(path):
        reader.read(entry)
        begun = reader.conversation.started_at
        if not_before is not None and begun is not None and begun < not_before:
            return None
    conversation = reader.conversation
    if not_before is not None and conversation.started_at is None:
        return None
    for event in conversation.events:
        event.for_edit = event.target in conversation.edited_files
    return conversation


def reread(conversation: Conversation, event: Event | Output) -> int:
    """Jetons relus ensuite : taille × réponses restantes dans le même morceau."""
    ends = conversation.segment_ends
    up_to = ends[event.segment] if event.segment < len(ends) else conversation.answers
    return event.tokens * max(up_to - event.answer_index, 0)


def _millions(tokens: int) -> str:
    return f"{tokens / 1e6:.2f} M"


def _table(
    title: str,
    conversations: list[Conversation],
    kinds: Collection[str],
    key: Callable[[Event], str | None],
    limit: int = 40,
) -> list[str]:
    """Tableau trié par jetons relus : une ligne par cible."""
    rows: dict[str, Counter[str]] = defaultdict(Counter)
    for conversation in conversations:
        for event in conversation.events:
            target = key(event) if event.kind in kinds else None
            if target is None:
                continue
            row = rows[target]
            row["lectures"] += 1
            row["partielles"] += event.partial
            row["lus"] += event.tokens
            row["relus"] += reread(conversation, event)
            row["avant modif"] += event.before_edit
    lines = [
        f"== {title}",
        (
            f"{'jetons relus':>13} {'jetons lus':>11} {'lect.':>6} {'part.':>6} "
            f"{'avant modif':>11}  cible"
        ),
    ]
    ordered = sorted(rows.items(), key=lambda item: -item[1]["relus"])
    for target, row in ordered[:limit]:
        lines.append(
            f"{_millions(row['relus']):>13} {row['lus'] / 1e3:>9.0f} k "
            f"{row['lectures']:>6} {row['partielles']:>6} {row['avant modif']:>11}  "
            f"{target}"
        )
    total_reread = sum(row["relus"] for row in rows.values())
    total_read = sum(row["lus"] for row in rows.values())
    lines.append(
        f"TOTAL : {_millions(total_reread)} relus, {total_read / 1e3:.0f} k lus"
    )
    return lines


def _document(event: Event) -> str | None:
    return event.target if category(event.target) in DOCUMENTS else None


def report_reads(
    conversations: list[Conversation], subagents: list[Conversation]
) -> list[str]:
    """Rapport `lectures` : ce qui est chargé, appelé et lu."""
    lines: list[str] = []
    for title, group, kinds, key in (
        (
            "Chargé d'office (CLAUDE.md, imports, mémoire)",
            conversations,
            {"instructions"},
            lambda event: event.target,
        ),
        (
            "Autres ajouts automatiques",
            conversations,
            {"skill_listing", "mcp", "hook", "edited"},
            lambda event: event.target,
        ),
        ("Skills appelés", conversations, {"skill"}, lambda event: event.target),
        (
            "Lectures par catégorie",
            conversations,
            READ_KINDS | {"grep"},
            lambda event: (
                "recherche (Grep, Glob)"
                if event.kind == "grep"
                else category(event.target)
            ),
        ),
        (
            "Documents lus (conversations principales)",
            conversations,
            READ_KINDS,
            _document,
        ),
        ("Documents lus (sous-agents)", subagents, READ_KINDS, _document),
    ):
        lines += ["", *_table(title, group, kinds, key)]
    return lines


def report_context(conversations: list[Conversation]) -> list[str]:
    """Rapport `contexte` : chargement de départ, ce qui est relu, façon de lire."""
    total = sum(conversation.context_total for conversation in conversations)
    firsts = [c.first_context for c in conversations if c.first_context]
    if not firsts or not total:
        return ["Aucune réponse de Claude dans ces conversations."]
    starting = sum(c.first_context * c.answers for c in conversations)
    lines = [
        (
            "Chargé avant la première réponse (mesuré) : médiane "
            f"{statistics.median(firsts) / 1e3:.0f} k jetons, "
            f"de {min(firsts) / 1e3:.0f} k à {max(firsts) / 1e3:.0f} k"
        ),
        (
            "Part du relu due à ce chargement (premier contexte × réponses) : "
            f"{starting / total:.0%} de {total / 1e6:.0f} M"
        ),
        "",
        "== Relu ensuite, par origine (jetons relus, part du relu)",
    ]
    origins: Counter[str] = Counter()
    for conversation in conversations:
        for output in conversation.outputs:
            origins[output.origin] += reread(conversation, output)
    for origin, tokens in origins.most_common(14):
        lines.append(f"{tokens / 1e6:>9.1f} M {tokens / total:>6.1%}  {origin}")

    lines += [
        "",
        "== Documents et skills lus pour s'informer, ou pour être modifiés",
        (
            f"{'relus (info)':>13} {'relus (modif)':>14} {'lect. info':>10} "
            f"{'dont cmd':>8}  document"
        ),
    ]
    rows: dict[str, Counter[str]] = defaultdict(Counter)
    ways: Counter[str] = Counter()
    for conversation in conversations:
        for event in conversation.events:
            if event.kind not in READ_KINDS or _document(event) is None:
                continue
            if event.kind == "read_cmd":
                ways["commande (git show, sed, cat…)"] += 1
            else:
                ways["Read partiel" if event.partial else "Read entier"] += 1
            row = rows[event.target]
            if event.for_edit:
                row["modif"] += reread(conversation, event)
            else:
                row["info"] += reread(conversation, event)
                row["lectures"] += 1
                row["commandes"] += event.kind == "read_cmd"
    for document, row in sorted(rows.items(), key=lambda item: -item[1]["info"])[:28]:
        lines.append(
            f"{_millions(row['info']):>13} {_millions(row['modif']):>14} "
            f"{row['lectures']:>10} {row['commandes']:>8}  {document}"
        )
    information = sum(row["info"] for row in rows.values())
    editing = sum(row["modif"] for row in rows.values())
    lines += [
        (
            f"TOTAL : {_millions(information)} relus pour s'informer "
            f"({information / total:.1%}), {_millions(editing)} pour modifier "
            f"({editing / total:.1%})"
        ),
        "",
        "Façon de lire les documents : "
        + ", ".join(f"{way} {count}" for way, count in ways.most_common()),
    ]
    return lines


@dataclass(frozen=True)
class ExpectedSkill:
    """Un skill attendu quand la conversation modifie certains fichiers."""

    label: str
    matches: Callable[[str], bool]
    skills: tuple[str, ...]


def _backend(
    path: str,
    code_folders: Sequence[str] = KIT_CODE_FOLDERS,
    ignore_case: bool = False,
) -> bool:
    """Fichier sous un dossier du code serveur (`projet.dossiers_code`).

    Chaque dossier est ramené à sa forme simple, comme le fait le rappel de
    skill (`.claude/hooks/skill_reminder.py`) : « ./backend », « backend//api »
    ou « backend\\api » désignent le même dossier que « backend », « backend/api ».
    `ignore_case` : casse ignorée, comme le rappel de skill ; seulement pour les
    dossiers lus dans kit.toml, pour qu'un dépôt sans lui mesure comme avant.
    """
    simple = (
        PurePosixPath(folder.replace("\\", "/")).as_posix() for folder in code_folders
    )
    prefixes = tuple(f"{folder}/" for folder in simple)
    if ignore_case:
        return path.lower().startswith(tuple(p.lower() for p in prefixes))
    return path.startswith(prefixes)


def expected_skills(
    code_folders: Sequence[str] = KIT_CODE_FOLDERS,
    ignore_case: bool = False,
) -> tuple[ExpectedSkill, ...]:
    """Skills attendus selon les fichiers modifiés ; `code_folders` : dossiers
    du code serveur (`projet.dossiers_code` de kit.toml), comparés sans tenir
    compte de la casse si `ignore_case`."""

    def backend(path: str) -> bool:
        return _backend(path, code_folders, ignore_case)

    return (
        ExpectedSkill(
            "modifie frontend/src (.ts, .tsx)",
            lambda path: (
                path.startswith("frontend/src/")
                and path.endswith((".ts", ".tsx"))
                and ".test." not in path
            ),
            (
                "ecrire-du-typescript",
                "concevoir-un-ecran",
                "verifier-dans-l-application",
            ),
        ),
        ExpectedSkill(
            "modifie un modèle ou une migration",
            lambda path: (
                backend(path) and ("/models" in path or "/migrations/" in path)
            ),
            ("modeliser-les-donnees",),
        ),
        ExpectedSkill(
            "modifie des tests pytest",
            lambda path: backend(path) and "/tests/" in path,
            ("ecrire-des-tests",),
        ),
        ExpectedSkill(
            "modifie du code backend (hors tests)",
            lambda path: (
                backend(path) and path.endswith(".py") and "/tests/" not in path
            ),
            ("preparer-une-modification",),
        ),
    )


# Valeurs du kit (dossier « backend ») ; le rapport passe par `expected_skills`
# avec les dossiers de kit.toml.
EXPECTED_SKILLS = expected_skills()

# Documents que `preparer-une-modification` faisait lire à chaque fois.
PLAN_DOCUMENTS = (
    "docs/listes-de-controle.md",
    "docs/questions-ouvertes.md",
    "docs/points-a-valider.md",
    "docs/guide-prompting.md",
    "docs/architecture.md",
)


def skill_opened(conversation: Conversation, skill: str) -> bool:
    """Le skill a été ouvert : par l'outil Skill, ou en lisant son SKILL.md
    sans le modifier ensuite."""
    skill_file = f".claude/skills/{skill}/SKILL.md"
    return any(
        (event.kind == "skill" and event.target == skill)
        or (
            event.kind in READ_KINDS
            and event.target == skill_file
            and not event.for_edit
        )
        for event in conversation.events
    )


def report_skills(
    conversations: list[Conversation],
    code_folders: Sequence[str] = KIT_CODE_FOLDERS,
    depot_skills: Sequence[str] | None = None,
    ignore_case: bool = False,
) -> list[str]:
    """Rapport `skills` : skill attendu ouvert, documents lus avant de modifier,
    DEPOT.md lu après l'ouverture de son skill.

    `code_folders` : dossiers du code serveur ; `depot_skills` : skills qui ont
    un DEPOT.md, ceux du dossier des skills du dépôt par défaut.
    """
    lines = ["== Skill attendu ouvert (outil Skill ou lecture du SKILL.md)"]
    for expected in expected_skills(code_folders, ignore_case):
        concerned = [
            c for c in conversations if any(map(expected.matches, c.edited_files))
        ]
        counts = ", ".join(
            f"{skill} : {sum(skill_opened(c, skill) for c in concerned)}/{len(concerned)}"
            for skill in expected.skills
        )
        lines.append(f"- {expected.label} ({len(concerned)} conversations) : {counts}")

    planned = [c for c in conversations if skill_opened(c, "preparer-une-modification")]
    lines += [
        "",
        f"== Conversations qui suivent preparer-une-modification : {len(planned)}",
    ]
    for document in PLAN_DOCUMENTS:
        read_before = sum(
            any(
                event.kind in READ_KINDS
                and event.target == document
                and event.before_edit
                for event in c.events
            )
            for c in planned
        )
        lines.append(
            f"- {document} lu avant la première modification : {read_before}/{len(planned)}"
        )

    many: Counter[str] = Counter()
    for conversation in conversations:
        per_skill = Counter(
            event.target
            for event in conversation.events
            if event.kind in READ_KINDS
            and event.target.endswith("SKILL.md")
            and not event.for_edit
        )
        many.update(target for target, count in per_skill.items() if count >= 5)
    lines += [
        "",
        "== Skills lus en 5 morceaux ou plus dans une conversation (nombre de conversations)",
        *(f"- {target} : {count}" for target, count in many.most_common(8)),
    ]
    present = skills_with_depot() if depot_skills is None else sorted(depot_skills)
    return [*lines, "", *report_depots(conversations, present)]


def skills_with_depot(skills_dir: Path | None = None) -> list[str]:
    """Skills du dépôt qui ont un DEPOT.md aujourd'hui (dossier absent : aucun)."""
    folder = SKILLS_DIR if skills_dir is None else skills_dir
    if not folder.is_dir():
        return []
    return sorted(path.parent.name for path in folder.glob(f"*/{DEPOT_FILE}"))


def opening_answer(conversation: Conversation, skill: str) -> int | None:
    """Numéro de la réponse qui a ouvert le skill la première fois (même
    définition que `skill_opened`), ou None."""
    skill_file = f".claude/skills/{skill}/SKILL.md"
    answers = [
        event.answer_index
        for event in conversation.events
        if (event.kind == "skill" and event.target == skill)
        or (
            event.kind in READ_KINDS
            and event.target == skill_file
            and not event.for_edit
        )
    ]
    return min(answers) if answers else None


def depot_reads(conversation: Conversation, skill: str) -> list[int]:
    """Numéros des réponses qui ont lu le DEPOT.md du skill pour s'informer
    (lu pour être modifié : non compté)."""
    depot_file = f".claude/skills/{skill}/{DEPOT_FILE}"
    return [
        event.answer_index
        for event in conversation.events
        if event.kind in READ_KINDS
        and event.target == depot_file
        and not event.for_edit
    ]


def report_depots(
    conversations: list[Conversation], depot_skills: Sequence[str]
) -> list[str]:
    """Section « DEPOT.md lu après l'ouverture de son skill ».

    Comparaison sur le numéro de réponse, pas sur l'ordre des lectures : une
    seule commande qui lit les deux fichiers range DEPOT.md avant SKILL.md
    (ordre alphabétique). « Lu ensuite » : dans la réponse qui ouvre le skill
    ou après ; « aussitôt » : dans cette réponse ou la suivante.
    """
    header = (
        "== DEPOT.md lu après l'ouverture de son skill "
        f"(DEPOT.md présents aujourd'hui : {len(depot_skills)})"
    )
    lines = [header]
    if not depot_skills:
        return [*lines, "Aucun DEPOT.md dans ce dépôt."]
    for skill in depot_skills:
        opened = read_after = read_at_once = 0
        for conversation in conversations:
            start = opening_answer(conversation, skill)
            if start is None:
                continue
            opened += 1
            later = [
                answer for answer in depot_reads(conversation, skill) if answer >= start
            ]
            read_after += bool(later)
            read_at_once += any(answer <= start + 1 for answer in later)
        lines.append(
            f"- {skill} : ouvert dans {opened} conversations ; DEPOT.md lu "
            f"ensuite : {read_after} ; dont aussitôt : {read_at_once}"
        )
    lines.append(
        "Limite : les DEPOT.md sont ceux du dossier au moment de la mesure ; une "
        "conversation plus ancienne qu'eux compte comme un oubli (--since)."
    )
    return lines


def _skills_with_kit_values(conversations: list[Conversation]) -> list[str]:
    """Rapport `skills` avec les dossiers du code de kit.toml, comparés sans
    tenir compte de la casse ; sans kit.toml, ceux du kit, comme avant."""
    values = load_kit_values()
    return report_skills(conversations, values.code_folders, ignore_case=values.found)


# Rapports, par nom : chacun reçoit les conversations principales et celles
# des sous-agents (seul `lectures` se sert des secondes).
REPORTS: dict[str, Callable[[list[Conversation], list[Conversation]], list[str]]] = {
    "lectures": report_reads,
    "contexte": lambda conversations, _subagents: report_context(conversations),
    "skills": lambda conversations, _subagents: _skills_with_kit_values(conversations),
}


def load_conversations(
    sources: list[Path], since: date | None, roots: Sequence[str] = ()
) -> tuple[list[Conversation], list[Conversation]]:
    """Conversations principales et sous-agents des dossiers `sources`.

    `since` : ne garder que les conversations commencées ce jour-là ou après,
    à l'heure du poste. Les conversations sans aucune réponse sont écartées.
    """
    start = (
        datetime.combine(since, time(), tzinfo=datetime.now().astimezone().tzinfo)
        if since
        else None
    )

    def read_all(files: list[Path], include_sidechain: bool) -> list[Conversation]:
        # None : hors période (voir `parse_conversation`).
        parsed = (parse_conversation(p, include_sidechain, roots, start) for p in files)
        return [c for c in parsed if c is not None and c.answers]

    main_files = [path for source in sources for path in sorted(source.glob("*.jsonl"))]
    sub_files = [
        path
        for source in sources
        for path in sorted(source.glob("*/subagents/*.jsonl"))
    ]
    return read_all(main_files, False), read_all(sub_files, True)


def run(
    sources: list[Path],
    reports: Iterable[str],
    since: date | None,
    roots: Sequence[str] = (),
) -> list[str]:
    """Lignes des rapports demandés, précédées d'un résumé de ce qui est lu.

    `roots` : dossiers du dépôt sur ce poste (voir `relative_path`).
    """
    conversations, subagents = load_conversations(sources, since, roots)
    if not conversations:
        return ["Aucune conversation à mesurer."]
    starts = sorted(c.started_at for c in conversations if c.started_at)
    period = (
        f"du {starts[0].astimezone():%d/%m/%Y} au {starts[-1].astimezone():%d/%m/%Y}"
        if starts
        else "période inconnue"
    )
    lines = [
        (
            f"Conversations principales : {len(conversations)} ; sous-agents : "
            f"{len(subagents)} ; {period}"
        ),
        (
            f"Réponses de Claude (principales) : "
            f"{sum(c.answers for c in conversations)} ; avec au moins une "
            f"modification de fichier : {sum(bool(c.edited_files) for c in conversations)}"
        ),
    ]
    for report in reports:
        # Un nom inconnu lève KeyError : argparse n'en laisse passer aucun.
        lines += ["", *REPORTS[report](conversations, subagents)]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "--report",
        choices=[*REPORTS, "tout"],
        default="tout",
        help="rapport à afficher (par défaut : les trois)",
    )
    parser.add_argument(
        "--since",
        type=date.fromisoformat,
        help="ne lire que les conversations commencées ce jour-là ou après (AAAA-MM-JJ)",
    )
    parser.add_argument(
        "--source",
        type=Path,
        action="append",
        help="dossier des conversations (par défaut : ceux de ce dépôt)",
    )
    args = parser.parse_args(argv)
    reports = list(REPORTS) if args.report == "tout" else [args.report]
    here = Path(__file__).resolve().parent
    try:
        # kit.toml invalide : refus avant toute lecture (KitValuesError, une
        # RuntimeError).
        load_kit_values()
        sources: list[Path] = args.source or default_source_dirs(here)
        roots = [root.as_posix() for root in worktree_roots(here)]
        for source in sources:
            if not source.is_dir():
                raise OSError(f"Dossier de conversations introuvable : {source}")
        lines = run(sources, reports, args.since, roots)
    except (RuntimeError, OSError) as error:
        # RuntimeError : dépôt Git introuvable (default_source_dirs), ou
        # kit.toml invalide (kit_values.py).
        print(error, file=sys.stderr)
        return 1
    # Sous Windows, la console n'est pas toujours en UTF-8 : les accents des
    # rapports seraient illisibles (constaté dans le projet d'origine).
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
