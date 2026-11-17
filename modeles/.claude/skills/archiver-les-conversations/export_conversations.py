"""Convertit les conversations Claude Code d'un poste en Markdown lisible.

Claude Code enregistre chaque conversation dans un fichier JSONL, sur le poste
(~/.claude/projects/<dossier>/<session>.jsonl). Ce fichier brut contient tout :
instructions internes, contenu des fichiers lus, résultats des commandes. Il est
trop gros et illisible pour le dépôt.

Ce script n'en garde que l'essentiel pour comprendre une décision :
- les messages du membre (y compris ceux envoyés pendant que Claude travaille) ;
- les réponses de Claude ;
- les commandes et outils utilisés, résumés sur une ligne.

Il écarte : les rappels automatiques (<system-reminder>), les notifications de
tâches, les messages internes, le raisonnement interne, les résultats des
commandes et le contenu des fichiers écrits. Les fichiers bruts restent sur le
poste.

Usage (depuis la racine du dépôt ou d'une copie de travail) :
    python .claude/skills/archiver-les-conversations/export_conversations.py \
        --member <Prénom> --dest docs/archives/conversations [--session <id>]

Par défaut, il lit les dossiers de conversations du dépôt principal et de toutes
ses copies de travail (worktrees), et les affiche avant d'exporter.

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Taille maximale d'un fichier Markdown produit, en octets. Le hook
# check-added-large-files refuse les fichiers de plus de 500 Ko : on reste
# en dessous avec une marge, en découpant une longue conversation en parties.
MAX_PART_BYTES = 400_000

# Longueur maximale du résumé d'une commande ou d'un appel d'outil.
MAX_TOOL_SUMMARY = 300

SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)

# Un lien web, jusqu'au premier caractère qui ne peut pas en faire partie dans
# un texte Markdown ou une commande (espace, guillemet, parenthèse...).
URL = re.compile(r"https?://[^\s<>\"'`()\[\]\\]+")
# Lien signé : il contient une clé d'accès temporaire à un fichier. Il ne doit
# jamais arriver dans le dépôt. Marques reconnues : signatures récentes d'Amazon
# S3 et de Google Cloud Storage (x-amz-, x-goog-), anciennes signatures et
# CloudFront (Signature, AWSAccessKeyId, GoogleAccessId, Key-Pair-Id), Azure
# (sig). « ; » avant le paramètre : lien copié depuis du HTML (« &amp; »).
SIGNED_URL_MARK = re.compile(
    r"x-amz-|x-goog-|[?&;](sig|signature|awsaccesskeyid|googleaccessid|key-pair-id)=",
    re.IGNORECASE,
)
SIGNED_URL_REPLACEMENT = "lien-signe-retire-de-l-archive"

# Liste des mots à masquer, propre au poste du membre et hors du dépôt : la
# mettre dans le dépôt y publierait justement ce qu'elle doit cacher.
MASK_FILE_NAME = "projet-mots-a-masquer.txt"  # <à adapter : nom du projet>
MASK_REPLACEMENT = "[retiré]"


@dataclass
class Block:
    """Un message affiché dans l'export : qui parle, quand, et quoi."""

    speaker: str
    timestamp: str
    lines: list[str] = field(default_factory=list)


@dataclass
class Conversation:
    """Ce que l'on garde d'une conversation pour l'export."""

    session_id: str
    title: str
    first_timestamp: str
    last_timestamp: str
    blocks: list[Block]


def main_repository_root(start: Path) -> Path:
    """Racine du dépôt principal, que `start` soit dans celui-ci ou dans une copie
    de travail (worktree).

    Une copie de travail a sa propre racine (`.claude/worktrees/<nom>/`), mais
    partage le dossier `.git` du dépôt principal : Git le donne avec
    `--git-common-dir`, et son dossier parent est la racine du dépôt principal.
    """
    git = shutil.which("git")
    if git is None:
        raise RuntimeError("Git est introuvable sur ce poste.")
    # Arguments fixes, sans shell : aucune saisie extérieure ne peut modifier la
    # commande (règle ruff S603 levée pour cette ligne).
    result = subprocess.run(  # noqa: S603
        [
            git,
            "-C",
            str(start),
            "rev-parse",
            "--path-format=absolute",
            "--git-common-dir",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"{start} n'est pas dans un dépôt Git : {result.stderr.strip()}"
        )
    return Path(result.stdout.strip()).resolve().parent


def default_source_dirs(start: Path) -> list[Path]:
    """Dossiers où Claude Code range les conversations de ce dépôt.

    Claude Code nomme le dossier d'un projet d'après son chemin, chaque caractère
    autre qu'une lettre ou un chiffre devenant « - ». Les copies de travail
    (worktrees), rangées dans le dépôt principal, ont un dossier dont le nom
    commence comme celui du dépôt principal : on part donc toujours de celui-ci,
    même lancé depuis une copie de travail. Les dossiers des copies supprimées
    depuis sont lus aussi.
    """
    root = main_repository_root(start)
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(root))
    projects = Path.home() / ".claude" / "projects"
    return sorted(p for p in projects.glob(f"{slug}*") if p.is_dir())


def format_timestamp(value: str) -> str:
    """Affiche un horodatage ISO avec son fuseau (UTC), à la minute."""
    if not value:
        return "date inconnue"
    moment = datetime.fromisoformat(value).astimezone(UTC)
    return moment.strftime("%Y-%m-%d %H:%M UTC")


def clean_member_text(text: str) -> str:
    """Retire d'un message du membre les rappels ajoutés automatiquement."""
    return SYSTEM_REMINDER.sub("", text).strip()


def summarize_tool(name: str, tool_input: dict[str, Any]) -> str:
    """Résume un appel d'outil sur une ligne, sans contenu de fichier."""
    description = str(tool_input.get("description", "")).strip()
    if name in {"Bash", "PowerShell"}:
        detail = str(tool_input.get("command", ""))
    elif name in {"Read", "Write", "Edit", "NotebookEdit"}:
        # Seulement le chemin : jamais le contenu écrit ou remplacé.
        detail = str(tool_input.get("file_path", ""))
    else:
        detail = json.dumps(tool_input, ensure_ascii=False)
    detail = " ".join(detail.split())
    if len(detail) > MAX_TOOL_SUMMARY:
        detail = detail[:MAX_TOOL_SUMMARY] + " […]"
    label = f"{description} : " if description else ""
    # Un accent grave dans la commande fermerait le bloc de code Markdown.
    safe_detail = detail.replace("`", "'")
    return f"> Outil `{name}` — {label}`{safe_detail}`"


def _member_text_from_content(content: Any) -> str:
    """Texte saisi par le membre, que le contenu soit une chaîne ou une liste."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            str(item.get("text", ""))
            for item in content
            if isinstance(item, dict) and item.get("type") == "text"
        ]
        return "\n\n".join(parts)
    return ""


def read_conversation(path: Path, member: str) -> Conversation | None:
    """Lit un fichier JSONL et en extrait les messages à archiver."""
    session_id = path.stem
    title = ""
    first = last = ""
    blocks: list[Block] = []

    def add(speaker: str, timestamp: str, line: str) -> None:
        # Les morceaux successifs d'une même réponse forment un seul bloc.
        if blocks and blocks[-1].speaker == speaker:
            blocks[-1].lines.append(line)
        else:
            blocks.append(Block(speaker, timestamp, [line]))

    with path.open(encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            try:
                entry = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(entry, dict):
                continue
            kind = entry.get("type")
            timestamp = str(entry.get("timestamp") or "")
            if kind == "custom-title":
                title = str(entry.get("customTitle", "")) or title
                continue
            if kind not in {"user", "assistant", "attachment"}:
                continue
            if entry.get("isSidechain") or entry.get("isMeta"):
                continue
            if entry.get("isCompactSummary"):
                continue
            if timestamp:
                first = first or timestamp
                last = timestamp

            if kind == "attachment":
                attachment = entry.get("attachment") or {}
                # Message envoyé par le membre pendant que Claude travaillait.
                if attachment.get("type") == "queued_command" and "human" in str(
                    attachment.get("origin", "")
                ):
                    text = clean_member_text(str(attachment.get("prompt", "")))
                    if text:
                        add(member, timestamp, text)
                continue

            content = (entry.get("message") or {}).get("content")
            if kind == "user":
                text = clean_member_text(_member_text_from_content(content))
                # Notifications automatiques de fin de tâche : pas un message.
                if text and not text.startswith("<task-notification>"):
                    add(member, timestamp, text)
                continue

            # Réponse de Claude : texte et appels d'outils, sans raisonnement interne.
            if not isinstance(content, list):
                continue
            for item in content:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "text" and str(item.get("text", "")).strip():
                    add("Claude", timestamp, str(item["text"]).strip())
                elif item.get("type") == "tool_use":
                    tool_input = item.get("input")
                    add(
                        "Claude",
                        timestamp,
                        summarize_tool(
                            str(item.get("name", "?")),
                            tool_input if isinstance(tool_input, dict) else {},
                        ),
                    )

    if not blocks:
        return None
    return Conversation(session_id, title or "Sans titre", first, last, blocks)


def mask_file() -> Path:
    """Emplacement de la liste des mots à masquer, sur le poste du membre."""
    return Path.home() / ".claude" / MASK_FILE_NAME


def load_masked_words(path: Path) -> list[str]:
    """Mots ou expressions à masquer : un par ligne ; lignes vides et lignes
    commençant par « # » ignorées. Aucune liste : rien à masquer."""
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [w for w in (line.strip() for line in lines) if w and not w.startswith("#")]


def redact(conversation: Conversation, words: list[str]) -> tuple[int, int]:
    """Retire de la conversation les liens signés et masque les mots de la liste.

    Appliqué à chaque export : un nouvel export remplace le précédent, et
    remettrait sinon ce qu'une relecture avait retiré à la main. Un mot est
    masqué partout, sans tenir compte des majuscules, même collé à d'autres
    caractères (« Paris » masque aussi « Parisien », ou « \\nParis » écrit dans
    une commande) : mieux vaut masquer trop que laisser passer. Renvoie le
    nombre de liens retirés et de mots masqués.
    """
    links = 0

    def replace_signed(match: re.Match[str]) -> str:
        nonlocal links
        if not SIGNED_URL_MARK.search(match.group()):
            return match.group()
        links += 1
        return SIGNED_URL_REPLACEMENT

    # Une seule recherche, du plus long au plus court : avec « Marie » puis
    # « Marie Dupont » dans la liste, remplacer d'abord « Marie » laisserait
    # « [retiré] Dupont ».
    longest_first = sorted(words, key=len, reverse=True)
    pattern = (
        re.compile("|".join(map(re.escape, longest_first)), re.IGNORECASE)
        if words
        else None
    )
    masked = 0

    def clean(text: str) -> str:
        nonlocal masked
        text = URL.sub(replace_signed, text)
        if pattern is not None:
            text, count = pattern.subn(MASK_REPLACEMENT, text)
            masked += count
        return text

    # Le titre aussi : il donne son nom au fichier.
    conversation.title = clean(conversation.title)
    for block in conversation.blocks:
        block.lines = [clean(line) for line in block.lines]
    return links, masked


def slugify(text: str) -> str:
    """Transforme un titre en nom de fichier : minuscules, sans accent."""
    ascii_text = (
        unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:60].strip("-") or "conversation"


def render(conversation: Conversation, member: str) -> list[str]:
    """Produit le Markdown, découpé en parties de taille raisonnable."""
    header = [
        f"# {conversation.title}",
        "",
        f"- Session Claude Code : `{conversation.session_id}`",
        f"- Membre : {member}",
        (
            f"- Du {format_timestamp(conversation.first_timestamp)} "
            f"au {format_timestamp(conversation.last_timestamp)}"
        ),
        (
            "- Version lisible produite par le skill `archiver-les-conversations` : "
            "messages et commandes, sans les résultats des commandes ni le contenu "
            "des fichiers. Le fichier brut reste sur le poste du membre."
        ),
        "",
        (
            "> Archive historique, non normative : la référence reste les documents "
            "du dépôt. À consulter pour vérifier l'origine d'une décision."
        ),
        "",
    ]
    continuation = [header[0], "", "(suite)", ""]
    parts: list[list[str]] = [header.copy()]
    size = len("\n".join(header).encode("utf-8"))
    blocks_in_part = 0
    for block in conversation.blocks:
        text = "\n".join(
            [f"## {block.speaker} — {format_timestamp(block.timestamp)}", ""]
            + [line + "\n" for line in block.lines]
        )
        # +1 : le saut de ligne qui sépare les blocs dans le fichier.
        block_size = len(text.encode("utf-8")) + 1
        # Nouvelle partie si la limite serait dépassée ; un bloc seul plus gros
        # que la limite reste entier plutôt que d'être coupé au milieu.
        if size + block_size > MAX_PART_BYTES and blocks_in_part > 0:
            parts.append(continuation.copy())
            size = len("\n".join(continuation).encode("utf-8"))
            blocks_in_part = 0
        parts[-1].append(text)
        size += block_size
        blocks_in_part += 1
    # Sans espace en fin de ligne : le hook trailing-whitespace les refuse.
    return [
        "\n".join(line.rstrip() for line in "\n".join(part).splitlines()).rstrip()
        + "\n"
        for part in parts
    ]


def export(conversation: Conversation, member: str, dest: Path) -> list[Path]:
    """Écrit l'export d'une conversation et remplace l'export précédent."""
    short_id = conversation.session_id[:8]
    dest.mkdir(parents=True, exist_ok=True)
    # Un nouvel export remplace l'ancien (titre ou nombre de parties changés).
    for old in dest.glob(f"*_{short_id}*.md"):
        old.unlink()
    date = (conversation.first_timestamp or "0000-00-00")[:10]
    base = f"{date}_{slugify(conversation.title)}_{short_id}"
    contents = render(conversation, member)
    written: list[Path] = []
    for index, content in enumerate(contents, start=1):
        suffix = f"_partie-{index}" if len(contents) > 1 else ""
        target = dest / f"{base}{suffix}.md"
        target.write_text(content, encoding="utf-8", newline="\n")
        written.append(target)
    return written


def completeness(conversation: Conversation) -> tuple[str, int]:
    """Clé de comparaison entre deux copies d'une même conversation."""
    return (conversation.last_timestamp, len(conversation.blocks))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--member", required=True, help="prénom du membre")
    parser.add_argument("--dest", required=True, type=Path, help="dossier d'arrivée")
    parser.add_argument(
        "--source",
        type=Path,
        action="append",
        help="dossier des conversations (par défaut : celui de ce dépôt)",
    )
    parser.add_argument(
        "--session",
        action="append",
        help="identifiant (ou début d'identifiant) d'une session à exporter ; "
        "toutes les sessions si absent",
    )
    args = parser.parse_args(argv)

    sources: list[Path] = args.source
    if not sources:
        try:
            # Le script vit dans le dépôt : on part de son propre dossier.
            sources = default_source_dirs(Path(__file__).resolve().parent)
        except RuntimeError as error:
            print(
                f"{error}\nIndiquer le dossier des conversations avec --source.",
                file=sys.stderr,
            )
            return 1
    if not sources:
        print("Aucun dossier de conversations trouvé.", file=sys.stderr)
        return 1
    missing = [source for source in sources if not source.is_dir()]
    for source in missing:
        print(f"Dossier de conversations introuvable : {source}", file=sys.stderr)
    if missing:
        return 1

    # Affichés à chaque export : un dossier manquant se voit aussitôt.
    print("Dossiers de conversations lus :")
    for source in sources:
        print(f"  {source} ({len(list(source.glob('*.jsonl')))} conversation(s))")
    args.dest.mkdir(parents=True, exist_ok=True)

    # Une conversation passée du dossier principal à une copie de travail
    # (worktree) existe en deux fichiers du même nom : le dossier de la copie en
    # garde un état partiel, arrêté au moment du passage. On lit tout avant
    # d'exporter, pour ne garder que le plus complet par session, quel que soit
    # l'ordre de lecture des dossiers.
    kept: dict[str, Conversation] = {}
    for source in sources:
        for path in sorted(source.glob("*.jsonl")):
            if args.session and not any(path.stem.startswith(s) for s in args.session):
                continue
            conversation = read_conversation(path, args.member)
            if conversation is None:
                continue
            previous = kept.get(conversation.session_id)
            if previous is None:
                kept[conversation.session_id] = conversation
                continue
            # Le plus complet : dernier message le plus tardif, puis le plus de
            # messages. Les horodatages ISO de Claude Code (même format, en UTC)
            # se comparent comme des chaînes.
            if completeness(conversation) > completeness(previous):
                kept[conversation.session_id] = conversation
            print(
                f"Session {conversation.session_id[:8]} présente dans plusieurs "
                "dossiers : seule la copie la plus complète est exportée."
            )

    words_path = mask_file()
    words = load_masked_words(words_path)
    if words:
        print(f"Mots à masquer lus dans {words_path} : {len(words)}")
    else:
        print(f"Aucune liste de mots à masquer ({words_path} absent ou vide).")

    count = links = masked = 0
    for conversation in kept.values():
        conversation_links, conversation_masked = redact(conversation, words)
        links += conversation_links
        masked += conversation_masked
        for target in export(conversation, args.member, args.dest):
            print(f"{target.name} ({target.stat().st_size // 1024} Ko)")
            count += 1
    print(f"{links} lien(s) signé(s) retiré(s), {masked} mot(s) masqué(s)")
    print(f"{count} fichier(s) écrit(s) dans {args.dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
