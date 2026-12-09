"""Ce qui est retiré d'une conversation avant son archivage dans le dépôt.

- Les liens signés : ils contiennent une clé d'accès temporaire à un fichier.
- Les mots à masquer, dont la liste est propre au poste du membre.

Utilisé par l'export des conversations (export_conversations.py).

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from kit_rules import KIT_PREFIX
from kit_values import kit_name

if TYPE_CHECKING:
    # Pour la vérification des types seulement : export_conversations importe
    # déjà ce module, les deux ne doivent pas s'importer l'un l'autre.
    from export_conversations import Conversation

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
# Nom du kit, renommé à l'usage avec le préfixe du dépôt (`.claude/kit.toml`).
MASK_FILE_NAME = "projet-mots-a-masquer.txt"
MASK_REPLACEMENT = "[retiré]"


def mask_file() -> Path:
    """Emplacement de la liste des mots à masquer, sur le poste du membre."""
    return Path.home() / ".claude" / kit_name(MASK_FILE_NAME)


def other_mask_files(path: Path) -> list[Path]:
    """Les autres listes de mots à masquer du poste (`*-mots-a-masquer.txt`,
    même dossier), quand la liste `path` du dépôt manque ; vide sinon.

    Une liste au nom d'un autre préfixe montre que le membre en tient une : si
    celle du dépôt manque (préfixe changé, dépôt mis à jour sans régler
    `projet.prefixe`), l'export doit refuser plutôt qu'archiver sans masquer
    (revue de sécurité de la pile). Un fichier vide au bon nom dit « rien à
    masquer »."""
    if path.is_file():
        return []
    suffix = MASK_FILE_NAME.removeprefix(KIT_PREFIX)  # « -mots-a-masquer.txt »
    return sorted(
        other
        for other in path.parent.glob(f"*{suffix}")
        if other.is_file() and other != path
    )


def load_masked_words(path: Path) -> list[str]:
    """Mots ou expressions à masquer : un par ligne ; lignes vides et lignes
    commençant par « # » ignorées. Aucune liste : rien à masquer."""
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [w for w in (line.strip() for line in lines) if w and not w.startswith("#")]


def file_name_form(text: str) -> str:
    """Un texte sous la forme qu'avaient les titres dans les noms de fichier
    avant les noms stables : minuscules, sans accent, tirets entre les
    mots (« Hélène Dupré » donne « helene-dupre »)."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.decode("ascii").lower()).strip("-")


# Longueur minimale de la forme de nom de fichier ajoutée à la recherche : un mot
# réduit à une ou deux lettres une fois ses accents retirés (« Lé » donne « le »)
# masquerait presque tout le texte.
MIN_FILE_NAME_FORM = 3


def masked_pattern(words: Sequence[str]) -> re.Pattern[str] | None:
    """La recherche des mots à masquer, commune au masquage (`redact`) et à la
    vérification des fichiers que l'export ne réécrit plus
    (`contains_masked_word`) ; None sans liste.

    Un mot est cherché partout, sans tenir compte des majuscules, même collé à
    d'autres caractères (« Paris » trouve aussi « Parisien », ou « \\nParis »
    écrit dans une commande) : mieux vaut masquer trop que laisser passer. Une
    seule recherche, du plus long au plus court : avec « Marie » puis « Marie
    Dupont » dans la liste, remplacer d'abord « Marie » laisserait « [retiré]
    Dupont ».

    Chaque mot est aussi cherché sous sa forme de nom de fichier
    (`file_name_form`) : un ancien nom de fichier contenait le titre sous cette
    forme, et il apparaît dans les commandes archivées, celles du renommage
    que demande l'export en premier (relecture des corrections d'une revue de
    sécurité)."""
    if not words:
        return None
    forms = (file_name_form(word) for word in words)
    variants = {*words, *(form for form in forms if len(form) >= MIN_FILE_NAME_FORM)}
    longest_first = sorted(variants, key=len, reverse=True)
    return re.compile("|".join(map(re.escape, longest_first)), re.IGNORECASE)


def contains_masked_word(text: str, words: Sequence[str]) -> bool:
    """Le texte contient-il un mot de la liste, cherché comme le masquage le
    cherche ? Pour un fichier déjà archivé que l'export ne réécrit plus (relevé par
    une revue de sécurité)."""
    pattern = masked_pattern(words)
    return pattern is not None and pattern.search(text) is not None


def redact(conversation: Conversation, words: list[str]) -> tuple[int, int]:
    """Retire de la conversation les liens signés et masque les mots de la liste.

    Appliqué à chaque export : un nouvel export remplace le précédent, et
    remettrait sinon ce qu'une relecture avait retiré à la main. Les mots sont
    cherchés par `masked_pattern`. Renvoie le nombre de liens retirés et de
    mots masqués.
    """
    links = 0

    def replace_signed(match: re.Match[str]) -> str:
        nonlocal links
        if not SIGNED_URL_MARK.search(match.group()):
            return match.group()
        links += 1
        return SIGNED_URL_REPLACEMENT

    pattern = masked_pattern(words)
    masked = 0

    def clean(text: str) -> str:
        nonlocal masked
        text = URL.sub(replace_signed, text)
        if pattern is not None:
            text, count = pattern.subn(MASK_REPLACEMENT, text)
            masked += count
        return text

    # Le titre aussi : il est écrit en première ligne du fichier (avant les noms
    # stables, il lui donnait aussi son nom ; un ancien nom gardé qui contient un
    # mot masqué est refusé par l'export). Et le modèle d'un sous-agent, écrit
    # dans son en-tête.
    conversation.title = clean(conversation.title)
    conversation.model = clean(conversation.model)
    for block in conversation.blocks:
        block.lines = [clean(line) for line in block.lines]
    return links, masked
