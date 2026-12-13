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

Le travail de chaque sous-agent (trace rangée dans
<dossier>/<session>/subagents/agent-<id>.jsonl) est exporté dans un fichier à
part, selon les mêmes règles ; la conversation porte, à l'endroit du lancement,
le nom de ce fichier.

Usage (depuis la racine du dépôt ou d'une copie de travail) :
    python .claude/skills/archiver-les-conversations/export_conversations.py \
        --member Camille --dest docs/archives/conversations [--session <id>]

Par défaut, il lit les dossiers de conversations du dépôt principal et de toutes
ses copies de travail (worktrees), et les affiche avant d'exporter.

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from conversation_folders import default_source_dirs
from merge_archives import check_archive_target
from redaction import (
    contains_masked_word,
    file_name_form,
    load_masked_words,
    mask_file,
    other_mask_files,
    redact,
)
from stack_check import StackCheckError

# Taille maximale d'un fichier Markdown produit, en octets. Le hook
# check-added-large-files refuse les fichiers de plus de 500 Ko : on reste
# en dessous avec une marge, en découpant une longue conversation en parties.
MAX_PART_BYTES = 400_000

# Longueur maximale du résumé d'une commande ou d'un appel d'outil.
MAX_TOOL_SUMMARY = 300

# Longueur à laquelle les titres étaient coupés dans les noms de fichier avant les
# noms stables, et longueur minimale d'un début de mot masqué reconnu à la fin d'un
# titre coupé (`title_holds_masked_word`).
OLD_TITLE_LIMIT = 60
MIN_CUT_PREFIX = 4

# Refus d'un ancien nom de fichier qui contient un mot de la liste à masquer
# (`named_with_masked_words`), et signal d'un fichier non réécrit qui en contient
# un (`stale_report`) : relevé par une revue de sécurité. Ni le mot ni
# l'ancien nom ne sont affichés, seulement l'identifiant de la conversation.
MASKED_NAME_REFUSAL = (
    "Refus : le nom de fichier d'une conversation déjà archivée contient un mot "
    "de la liste à masquer (conversation(s) {ids}). L'export garde le nom d'une "
    "conversation archivée et ne le corrigerait pas. Renommer ses fichiers "
    "(`*_<identifiant>*.md`) au format `<date>_<identifiant>`, en gardant leur "
    "fin (`_partie-N`, `_sous-agent-…`), avec `git mv`, dans un commit séparé, "
    "puis relancer l'export (skill archiver-les-conversations, section 3). Rien "
    "n'a été écrit."
)

# Refus quand la liste des mots à masquer du dépôt manque alors qu'une autre
# est sur le poste (`other_mask_files`) : l'export archiverait tout sans
# masquer (revue de sécurité de la pile). Seul le nombre des autres listes est
# donné : leur nom porte le préfixe d'un autre dépôt, et cette sortie peut
# finir dans une conversation archivée.
LOST_MASK_FILE_REFUSAL = (
    "Liste des mots à masquer introuvable : {path} n'existe pas, alors que "
    "{count} autre(s) liste(s) « *-mots-a-masquer.txt » sont dans {folder}. Le "
    "préfixe du dépôt a peut-être changé (« projet.prefixe » de "
    ".claude/kit.toml). Renommer la liste de ce dépôt à ce nom, ou créer à ce "
    "nom un fichier vide s'il n'y a rien à masquer. Rien n'a été écrit."
)
STALE_MASKED_FLAG = (
    " (contient un mot de la liste à masquer : le montrer au membre, puis le "
    "retirer avec `git rm`, après son accord, dans un commit séparé)"
)

SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)

# Sous-agents. Claude Code range la trace d'un sous-agent à côté de sa
# conversation (<dossier>/<session>/subagents/agent-<id>.jsonl) ; dans la
# conversation, le résultat du lancement porte son identifiant (`agentId`).
SUBAGENT_SPEAKER = "Sous-agent"
# Dans la trace, les messages « utilisateur » sont les consignes de Claude.
SUBAGENT_BRIEF_SPEAKER = "Claude (consigne)"
# L'identifiant vient d'un fichier lu sur le poste et sert à construire des noms
# de fichiers : minuscules et chiffres seulement, comme ceux de Claude Code. Ni
# « ../ » (lire ou écrire hors des dossiers prévus), ni « _ » (un nom pris pour
# celui d'une autre conversation), ni majuscule (sous Windows, « ABC » et « abc »
# désignent le même fichier) : relevé par une revue de sécurité.
SUBAGENT_ID = re.compile(r"[a-z0-9]{1,64}")
# Caractère nul : retiré de tout texte lu, avant le nettoyage. Sinon, glissé au
# milieu d'un mot à masquer ou d'un lien signé, il les cacherait au nettoyage
# (relevé par une revue de sécurité). Il ne sert plus qu'au repère ci-dessous.
NUL = "\x00"
# Repère laissé à l'endroit du lancement, remplacé à l'écriture par le nom du
# fichier du sous-agent, qui n'est connu qu'à ce moment. Le texte lu ne contenant
# plus de caractère nul, il ne peut ni imiter ce repère, ni être pris pour lui.
SUBAGENT_MARK = NUL + "{}" + NUL
SUBAGENT_MARK_PATTERN = re.compile(NUL + "([a-z0-9]{1,64})" + NUL)
SUBAGENT_TRACE_MISSING = "trace absente du poste"

# Une conversation dont le dernier message a moins de 30 minutes est peut-être
# encore en cours : son export n'en a que le début, et la suite partira au
# prochain archivage. Simple avertissement (décision d'équipe).
ACTIVE_MINUTES = 30


@dataclass
class Block:
    """Un message affiché dans l'export : qui parle, quand, et quoi."""

    speaker: str
    timestamp: str
    lines: list[str] = field(default_factory=list)


@dataclass
class SubagentLaunch:
    """Un sous-agent lancé dans une conversation."""

    agent_id: str
    description: str
    model: str


@dataclass
class Conversation:
    """Ce que l'on garde d'une conversation (ou d'un sous-agent) pour l'export."""

    session_id: str
    title: str
    first_timestamp: str
    last_timestamp: str
    blocks: list[Block]
    # Fichier JSONL lu : ses sous-agents sont rangés dans un dossier voisin.
    source: Path | None = None
    launches: list[SubagentLaunch] = field(default_factory=list)
    # Pour un sous-agent seulement : sa conversation d'origine et son modèle.
    parent: Conversation | None = None
    model: str = ""


def format_timestamp(value: str) -> str:
    """Affiche un horodatage ISO avec son fuseau (UTC), à la minute."""
    if not value:
        return "date inconnue"
    moment = datetime.fromisoformat(value).astimezone(UTC)
    return moment.strftime("%Y-%m-%d %H:%M UTC")


def clean_member_text(text: str) -> str:
    """Retire d'un message du membre les rappels ajoutés automatiquement."""
    return SYSTEM_REMINDER.sub("", text).strip()


def one_line(text: str) -> str:
    """Texte ramené à une ligne courte, sans accent grave : un accent grave
    fermerait le bloc de code Markdown qui l'entoure. Sans caractère nul."""
    line = " ".join(text.replace(NUL, "").split())
    if len(line) > MAX_TOOL_SUMMARY:
        line = line[:MAX_TOOL_SUMMARY] + " […]"
    return line.replace("`", "'")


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
    label = f"{description} : " if description else ""
    return f"> Outil `{name}` — {label}`{one_line(detail)}`"


def subagent_launch_line(result: dict[str, Any]) -> tuple[str, SubagentLaunch | None]:
    """Ligne affichée à l'endroit où un sous-agent est lancé, sans le repère du
    lien, et le lancement retenu (aucun si l'identifiant est inutilisable comme
    nom de fichier)."""
    agent_id = str(result.get("agentId", ""))
    if not SUBAGENT_ID.fullmatch(agent_id):
        return "> Sous-agent : identifiant de sous-agent illisible, non exporté", None
    launch = SubagentLaunch(
        agent_id,
        one_line(str(result.get("description", ""))),
        one_line(str(result.get("resolvedModel", ""))),
    )
    label = f" — {launch.description}" if launch.description else ""
    return f"> Sous-agent `{agent_id}`{label} : ", launch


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


def read_conversation(
    path: Path, member: str, *, subagent: bool = False
) -> Conversation | None:
    """Lit un fichier JSONL et en extrait les messages à archiver.

    `subagent` : le fichier est la trace d'un sous-agent. Tous ses messages y sont
    marqués « sidechain » ; ceux de l'« utilisateur » sont les consignes de
    Claude, et les réponses sont celles du sous-agent.
    """
    session_id = path.stem
    title = ""
    first = last = ""
    blocks: list[Block] = []
    launches: list[SubagentLaunch] = []
    asker = SUBAGENT_BRIEF_SPEAKER if subagent else member
    answerer = SUBAGENT_SPEAKER if subagent else "Claude"

    def add(speaker: str, timestamp: str, line: str, mark: str = "") -> None:
        # Tout texte lu perd ses caractères nuls avant le nettoyage (NUL) ; seul
        # le repère d'un lien de sous-agent (`mark`), ajouté ici, en contient.
        line = line.replace(NUL, "") + mark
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
                title = str(entry.get("customTitle", "")).replace(NUL, "") or title
                continue
            if kind not in {"user", "assistant", "attachment"}:
                continue
            # Dans une conversation, un message « sidechain » vient d'un sous-agent
            # (ancien format de Claude Code) : son travail n'y est pas repris.
            if entry.get("isMeta") or (entry.get("isSidechain") and not subagent):
                continue
            if entry.get("isCompactSummary"):
                continue
            if timestamp:
                first = first or timestamp
                last = timestamp

            if kind == "attachment":
                # Le membre n'écrit jamais directement à un sous-agent.
                if subagent:
                    continue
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
                result = entry.get("toolUseResult")
                # Résultat du lancement d'un sous-agent : un lien vers son
                # travail, à la place du rapport (un résultat d'outil, écarté).
                if not subagent and isinstance(result, dict) and "agentId" in result:
                    line, launch = subagent_launch_line(result)
                    mark = SUBAGENT_MARK.format(launch.agent_id) if launch else ""
                    add("Claude", timestamp, line, mark)
                    if launch and all(launch.agent_id != x.agent_id for x in launches):
                        launches.append(launch)
                    continue
                text = clean_member_text(_member_text_from_content(content))
                # Notifications automatiques de fin de tâche : pas un message.
                if text and not text.startswith("<task-notification>"):
                    add(asker, timestamp, text)
                continue

            # Réponse : texte et appels d'outils, sans raisonnement interne.
            if not isinstance(content, list):
                continue
            for item in content:
                if not isinstance(item, dict):
                    continue
                if item.get("type") == "text" and str(item.get("text", "")).strip():
                    add(answerer, timestamp, str(item["text"]).strip())
                elif item.get("type") == "tool_use":
                    tool_input = item.get("input")
                    add(
                        answerer,
                        timestamp,
                        summarize_tool(
                            str(item.get("name", "?")),
                            tool_input if isinstance(tool_input, dict) else {},
                        ),
                    )

    if not blocks:
        return None
    return Conversation(
        session_id,
        title or "Sans titre",
        first,
        last,
        blocks,
        source=path,
        launches=launches,
    )


def read_subagents(conversation: Conversation, member: str) -> list[Conversation]:
    """Travail des sous-agents lancés dans la conversation.

    Lu dans le dossier du fichier de la conversation : pour une conversation
    présente dans deux dossiers, celui de la copie gardée. Une trace absente est
    passée : la conversation le signale à l'endroit du lancement.
    """
    if conversation.source is None:
        return []
    folder = conversation.source.parent / conversation.source.stem / "subagents"
    subagents: list[Conversation] = []
    for launch in conversation.launches:
        trace = folder / f"agent-{launch.agent_id}.jsonl"
        if not trace.is_file():
            continue
        subagent = read_conversation(trace, member, subagent=True)
        if subagent is None:
            continue
        subagent.session_id = launch.agent_id
        subagent.title = (
            f"Sous-agent : {launch.description}" if launch.description else "Sous-agent"
        )
        subagent.parent = conversation
        subagent.model = launch.model
        subagents.append(subagent)
    return subagents


def header_lines(conversation: Conversation, member: str) -> list[str]:
    """En-tête de l'export : d'où vient le texte, et ce qui en a été retiré."""
    dates = (
        f"- Du {format_timestamp(conversation.first_timestamp)} "
        f"au {format_timestamp(conversation.last_timestamp)}"
    )
    parent = conversation.parent
    if parent is None:
        origin = [
            f"- Session Claude Code : `{conversation.session_id}`",
            f"- Membre : {member}",
            dates,
            (
                "- Version lisible produite par le skill `archiver-les-conversations` "
                ": messages et commandes, sans les résultats des commandes ni le "
                "contenu des fichiers. Le fichier brut reste sur le poste du membre."
            ),
        ]
    else:
        origin = [
            f"- Sous-agent Claude Code : `{conversation.session_id}`",
            (
                f"- Lancé depuis la conversation « {parent.title} » (session "
                f"`{parent.session_id}`), archivée sous le même nom de fichier, "
                "sans la fin `_sous-agent-…`"
            ),
            f"- Modèle : {conversation.model or 'inconnu'}",
            f"- Membre : {member}",
            dates,
            (
                "- Version lisible produite par le skill `archiver-les-conversations` "
                ": consignes de Claude, messages et commandes du sous-agent, sans "
                "les résultats des commandes ni le contenu des fichiers. La trace "
                "brute reste sur le poste du membre."
            ),
        ]
    return [
        f"# {conversation.title}",
        "",
        *origin,
        "",
        (
            "> Archive historique, non normative : la référence reste les documents "
            "du dépôt. À consulter pour vérifier l'origine d'une décision."
        ),
        "",
    ]


def render(
    conversation: Conversation, member: str, links: dict[str, str] | None = None
) -> list[str]:
    """Produit le Markdown, découpé en parties de taille raisonnable.

    `links` : pour chaque sous-agent exporté, le texte qui remplace le repère
    laissé à l'endroit de son lancement (le nom de son fichier).
    """
    found = links or {}

    def with_links(line: str) -> str:
        line = SUBAGENT_MARK_PATTERN.sub(
            lambda match: found.get(match.group(1), SUBAGENT_TRACE_MISSING), line
        )
        # Un repère abîmé par un mot masqué ne laisse aucun caractère nul dans le
        # fichier. Seuls les repères en contiennent (NUL) : les retirer après le
        # nettoyage ne peut plus faire réapparaître un mot ou un lien.
        return line.replace(NUL, "")

    header = header_lines(conversation, member)
    continuation = [header[0], "", "(suite)", ""]
    parts: list[list[str]] = [header.copy()]
    size = len("\n".join(header).encode("utf-8"))
    blocks_in_part = 0
    for block in conversation.blocks:
        text = "\n".join(
            [f"## {block.speaker} — {format_timestamp(block.timestamp)}", ""]
            + [with_links(line) + "\n" for line in block.lines]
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


def write_parts(dest: Path, base: str, contents: list[str]) -> list[Path]:
    """Écrit les parties d'un export : `<base>.md`, puis `<base>_partie-2.md`,
    `<base>_partie-3.md`…

    La première partie garde toujours le même nom, même quand la conversation
    grandit au-delà d'une partie : une autre branche qui a modifié `<base>.md`
    se fusionne alors sans conflit (le pilote garde la version la plus
    complète, merge_archives.py). Exception : une conversation découpée
    avant les noms stables, dont la première partie s'appelle déjà
    `<base>_partie-1.md`, garde ce nom."""
    numbered_first = (dest / f"{base}_partie-1.md").exists()
    written: list[Path] = []
    for index, content in enumerate(contents, start=1):
        numbered = index > 1 or numbered_first
        suffix = f"_partie-{index}" if numbered else ""
        target = dest / f"{base}{suffix}.md"
        target.write_text(content, encoding="utf-8", newline="\n")
        written.append(target)
    return written


def archived_base(dest: Path, short_id: str) -> str | None:
    """Nom (sans partie ni `.md`) sous lequel la conversation `short_id` est
    déjà archivée dans `dest`, ou None.

    Seuls les noms au format exact d'une conversation archivée comptent : un
    simple « contient l'identifiant » prendrait aussi une autre conversation dont
    le titre commence par lui (relevé par une revue de sécurité). Si plusieurs
    noms existent (reste d'un ancien renommage), le premier dans l'ordre
    alphabétique est gardé, toujours le même."""
    pattern = re.compile(
        r"(\d{4}-\d{2}-\d{2}_(?:[a-z0-9-]*_)?"
        + re.escape(short_id)
        + r")(?:_partie-\d+)?\.md"
    )
    bases = sorted(
        found[1]
        for path in dest.glob(f"*{short_id}*.md")
        if (found := pattern.fullmatch(path.name))
    )
    return bases[0] if bases else None


def conversation_files(dest: Path, short_id: str) -> list[Path]:
    """Fichiers déjà archivés de la conversation `short_id` dans `dest`, sous
    tous ses noms (ancien et nouveau format), parties et sous-agents compris.
    Même format exact que `archived_base`, sous-agents en plus."""
    pattern = re.compile(
        r"\d{4}-\d{2}-\d{2}_(?:[a-z0-9-]*_)?"
        + re.escape(short_id)
        + r"(?:_sous-agent-"
        + SUBAGENT_ID.pattern
        + r")?(?:_partie-\d+)?\.md"
    )
    return sorted(
        path for path in dest.glob(f"*{short_id}*.md") if pattern.fullmatch(path.name)
    )


def title_holds_masked_word(title: str, forms: Sequence[str]) -> bool:
    """Le titre d'un ancien nom de fichier contient-il l'une de ces formes de
    mots masqués ?

    Les anciens titres étaient coupés à `OLD_TITLE_LIMIT` caractères, puis
    débarrassés d'un tiret final : un titre de cette longueur a peut-être été
    coupé au milieu d'un mot. Sa fin compte alors si elle est le début d'une
    forme, sur `MIN_CUT_PREFIX` caractères au moins (relecture des corrections
    d'une revue de sécurité). Refuser un peu trop ne coûte qu'un
    renommage."""
    if any(form in title for form in forms):
        return True
    if len(title) < OLD_TITLE_LIMIT - 1:
        return False
    return any(
        title.endswith(form[:length])
        for form in forms
        for length in range(MIN_CUT_PREFIX, len(form))
    )


def named_with_masked_words(
    dest: Path, short_ids: Sequence[str], words: Sequence[str]
) -> list[str]:
    """Conversations (identifiants courts) dont un fichier déjà archivé garde un
    ancien nom, `date_<titre>_<identifiant>…`, dont le titre contient un mot de
    la liste sous sa forme de nom de fichier, même coupé en fin de titre
    (`title_holds_masked_word` ; relevé par une revue de sécurité).
    L'export garde ce nom (`export`) : le masquage du texte ne le corrige
    pas."""
    forms = [form for form in map(file_name_form, words) if form]
    named: list[str] = []
    for short_id in short_ids if forms else ():
        title = re.compile(r"\d{4}-\d{2}-\d{2}_([a-z0-9-]+)_" + re.escape(short_id))
        if any(
            (found := title.match(path.name))
            and title_holds_masked_word(found[1], forms)
            for path in conversation_files(dest, short_id)
        ):
            named.append(short_id)
    return sorted(named)


def export(
    conversation: Conversation,
    member: str,
    dest: Path,
    subagents: Sequence[Conversation] = (),
) -> list[Path]:
    """Écrit l'export d'une conversation et de ses sous-agents, à la place de
    l'export précédent.

    Noms stables : la même conversation, archivée
    sur deux branches de la pile, doit avoir le même nom des deux côtés, sans
    quoi leur fusion donnerait deux fichiers (un doublon). Une conversation déjà
    archivée garde donc son nom, même si son titre change ; une nouvelle
    s'appelle `AAAA-MM-JJ_<identifiant>.md` (son titre est en première ligne du
    fichier). Rien n'est plus effacé : une partie en moins ou la trace d'un
    sous-agent disparue du poste laissent l'ancien fichier, plutôt qu'une
    suppression qui ferait un conflit avec une autre branche ; le bilan le nomme
    (`stale_report`). Un ancien nom qui contient un mot masqué est refusé avant
    l'écriture (`named_with_masked_words`).

    Le fichier d'un sous-agent porte le nom de sa conversation suivi de
    `_sous-agent-<identifiant>` : il se range juste après elle.
    """
    short_id = conversation.session_id[:8]
    dest.mkdir(parents=True, exist_ok=True)
    date = (conversation.first_timestamp or "0000-00-00")[:10]
    base = archived_base(dest, short_id) or f"{date}_{short_id}"
    subagent_files: list[Path] = []
    links: dict[str, str] = {}
    for subagent in subagents:
        # Identifiant déjà vérifié (SUBAGENT_ID) : sans risque dans un nom.
        sub_base = f"{base}_sous-agent-{subagent.session_id}"
        files = write_parts(dest, sub_base, render(subagent, member))
        links[subagent.session_id] = f"fichier `{files[0].name}`"
        subagent_files.extend(files)
    main_files = write_parts(dest, base, render(conversation, member, links))
    return main_files + subagent_files


def completeness(conversation: Conversation) -> tuple[str, int]:
    """Clé de comparaison entre deux copies d'une même conversation source,
    lues avant tout masquage.

    Le pilote de fusion, lui, compare des archives déjà masquées : il ne
    départage qu'au dernier horodatage, jamais à la longueur, qui favoriserait
    un nom en clair (`merge_archives.merge_conversation`)."""
    return (conversation.last_timestamp, len(conversation.blocks))


def snapshot(dest: Path) -> dict[str, bytes]:
    """Contenu des exports déjà présents dans `dest`, avant d'en écrire."""
    if not dest.is_dir():
        return {}
    return {path.name: path.read_bytes() for path in dest.glob("*.md")}


def export_report(
    before: dict[str, bytes], dest: Path, written: Sequence[Path]
) -> list[str]:
    """Bilan de l'export, comparé à ce que contenait `dest` (`before`) : ce qui
    est nouveau, mis à jour, inchangé ou retiré. Seuls les changements sont
    nommés : ce sont eux qui partiront au commit. L'export n'efface plus rien
    (`export`) : un fichier retiré l'a été par un autre
    moyen, à vérifier avant le commit."""
    new = [path for path in written if path.name not in before]
    updated = [
        path
        for path in written
        if path.name in before and path.read_bytes() != before[path.name]
    ]
    removed = sorted(name for name in before if not (dest / name).exists())
    unchanged = len(written) - len(new) - len(updated)
    lines = [
        (
            f"Bilan : {len(new)} nouveau(x), {len(updated)} mis à jour, "
            f"{unchanged} inchangé(s), {len(removed)} retiré(s)."
        )
    ]
    for label, paths in (("Nouveau", new), ("Mis à jour", updated)):
        lines.extend(
            f"  {label} : {path.name} ({path.stat().st_size // 1024} Ko)"
            for path in paths
        )
    lines.extend(f"  Retiré : {name}" for name in removed)
    return lines


def stale_report(stale: Sequence[Path], words: Sequence[str]) -> list[str]:
    """Fichiers des conversations exportées que cet export n'a pas réécrits :
    le fichier d'un sous-agent disparu du poste, une partie en trop, un ancien
    nom resté à côté du nouveau (l'export n'efface plus rien, `export`).

    Avant une revue de sécurité, ils n'étaient nommés
    nulle part : ni la vérification des données personnelles ni la relance de
    l'export après l'ajout d'un mot à la liste ne les voyaient. Ils sont nommés
    pour être vérifiés avec les fichiers exportés, et celui qui contient un mot
    de la liste est signalé, sans le mot."""
    if not stale:
        return []
    lines = [
        (
            f"Non réécrits par cet export : {len(stale)}, à vérifier avec les "
            "fichiers exportés."
        )
    ]
    for path in stale:
        text = path.read_text(encoding="utf-8", errors="replace")
        flag = STALE_MASKED_FLAG if contains_masked_word(text, words) else ""
        lines.append(f"  Non réécrit : {path.name}{flag}")
    return lines


def active_conversations(
    conversations: Sequence[Conversation], now: datetime
) -> list[str]:
    """Conversations dont le dernier message a moins de `ACTIVE_MINUTES`
    minutes à l'instant `now` : peut-être encore en cours."""
    lines: list[str] = []
    for conversation in conversations:
        try:
            last = datetime.fromisoformat(conversation.last_timestamp)
        except ValueError:
            continue
        if last.tzinfo is None:
            continue
        age = now - last
        if timedelta(0) <= age < timedelta(minutes=ACTIVE_MINUTES):
            title = conversation.title or "sans titre"
            lines.append(
                f"  « {title} » ({conversation.session_id[:8]}), dernier message "
                f"il y a {int(age.total_seconds() // 60)} min"
            )
    return lines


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

    # Avant toute écriture : la branche déclare le pilote de fusion et le poste
    # l'a réglé, pour que les PR du dessus intègrent ces archives sans conflit
    # (merge_archives.py).
    try:
        check_archive_target(args.dest)
    except StackCheckError as error:
        print(error, file=sys.stderr)
        return 1

    # Avant toute écriture, y compris celle du dossier d'arrivée : une liste de
    # mots à masquer perdue est refusée, avec ou sans .claude/kit.toml (seule
    # exception à « sans kit.toml, comme avant » ; `LOST_MASK_FILE_REFUSAL`).
    words_path = mask_file()
    others = other_mask_files(words_path)
    if others:
        print(
            LOST_MASK_FILE_REFUSAL.format(
                path=words_path, count=len(others), folder=words_path.parent
            ),
            file=sys.stderr,
        )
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

    words = load_masked_words(words_path)
    if words:
        print(f"Mots à masquer lus dans {words_path} : {len(words)}")
    else:
        print(f"Aucune liste de mots à masquer ({words_path} absent ou vide).")

    # Avant toute écriture : un ancien nom gardé ne doit pas contenir un mot de
    # la liste (`named_with_masked_words`).
    short_ids = [conversation.session_id[:8] for conversation in kept.values()]
    named = named_with_masked_words(args.dest, short_ids, words)
    if named:
        print(MASKED_NAME_REFUSAL.format(ids=", ".join(named)), file=sys.stderr)
        return 1

    before = snapshot(args.dest)
    written: list[Path] = []
    links = masked = subagent_count = 0
    for conversation in kept.values():
        # Tout est nettoyé avant l'écriture : l'en-tête d'un sous-agent reprend
        # le titre de sa conversation.
        exported = [conversation, *read_subagents(conversation, args.member)]
        for part in exported:
            part_links, part_masked = redact(part, words)
            links += part_links
            masked += part_masked
        subagent_count += len(exported) - 1
        written.extend(export(conversation, args.member, args.dest, exported[1:]))
    print(f"{links} lien(s) signé(s) retiré(s), {masked} mot(s) masqué(s)")
    print(f"{subagent_count} sous-agent(s) exporté(s)")
    print(f"{len(written)} fichier(s) écrit(s) dans {args.dest}")
    rewritten = set(written)
    stale = [
        path
        for short_id in short_ids
        for path in conversation_files(args.dest, short_id)
        if path not in rewritten
    ]
    for line in [
        *export_report(before, args.dest, written),
        *stale_report(stale, words),
    ]:
        print(line)
    active = active_conversations(list(kept.values()), datetime.now(UTC))
    if active:
        print(
            f"Conversations peut-être encore en cours (dernier message il y a "
            f"moins de {ACTIVE_MINUTES} minutes) : leur suite partira au "
            "prochain archivage."
        )
        for line in active:
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
