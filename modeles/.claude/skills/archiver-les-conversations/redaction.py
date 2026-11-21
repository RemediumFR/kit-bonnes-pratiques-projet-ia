"""Ce qui est retiré d'une conversation avant son archivage dans le dépôt.

- Les liens signés : ils contiennent une clé d'accès temporaire à un fichier.
- Les mots à masquer, dont la liste est propre au poste du membre.

Utilisé par l'export des conversations (export_conversations.py).

Voir le skill `archiver-les-conversations` (SKILL.md, même dossier).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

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
MASK_FILE_NAME = "projet-mots-a-masquer.txt"  # <à adapter : nom du projet>
MASK_REPLACEMENT = "[retiré]"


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

    # Le titre aussi : il donne son nom au fichier. Et le modèle d'un sous-agent,
    # écrit dans son en-tête.
    conversation.title = clean(conversation.title)
    conversation.model = clean(conversation.model)
    for block in conversation.blocks:
        block.lines = [clean(line) for line in block.lines]
    return links, masked
