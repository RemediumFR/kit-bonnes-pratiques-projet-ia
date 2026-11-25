"""Tests de ce qui est retiré de l'archive : liens signés et mots à masquer."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import export_conversations as ec
import pytest
import redaction
from conftest import (
    MEMBER,
    PLAIN_LINK,
    SIGNED_AZURE,
    SIGNED_GOOGLE,
    SIGNED_S3,
    write_jsonl,
)
from faker import Faker

# Dossier personnel vide pour chaque test de ce fichier (`empty_home`,
# conftest.py).
pytestmark = pytest.mark.usefixtures("empty_home")


def test_signed_links_are_removed_everywhere(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ts = "2026-11-09T10:00:00.000Z"
    write_jsonl(
        tmp_path / "liens000-0000.jsonl",
        [
            {
                "type": "user",
                "timestamp": ts,
                "message": {"content": f"Voici le rapport : [rapport]({SIGNED_S3})"},
            },
            {
                "type": "assistant",
                "timestamp": ts,
                "message": {
                    "content": [
                        {
                            "type": "text",
                            "text": f"Lu : {SIGNED_GOOGLE} et {PLAIN_LINK}",
                        },
                        {
                            "type": "tool_use",
                            "name": "Bash",
                            "input": {"command": f'curl -s "{SIGNED_AZURE}"'},
                        },
                    ]
                },
            },
        ],
    )
    out = tmp_path / "out"

    assert (
        ec.main(["--member", MEMBER, "--dest", str(out), "--source", str(tmp_path)])
        == 0
    )

    (written,) = out.iterdir()
    text = written.read_text(encoding="utf-8")
    for secret in ["X-Amz", "X-Goog", "sig=", "FAUSSECLE", "abc123", "SIGNATURE"]:
        assert secret not in text, secret
    assert "[rapport](lien-signe-retire-de-l-archive)" in text
    assert text.count("lien-signe-retire-de-l-archive") == 3
    # Un lien ordinaire est gardé, même si le mot « signature » y figure.
    assert PLAIN_LINK in text
    assert "3 lien(s) signé(s) retiré(s)" in capsys.readouterr().out


def test_words_listed_on_the_member_computer_are_masked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mask_file = Path.home() / ".claude" / "projet-mots-a-masquer.txt"
    mask_file.parent.mkdir()
    mask_file.write_text(
        "# Un mot ou une expression par ligne.\n\nVillefictive\n", encoding="utf-8"
    )
    ts = "2026-11-09T10:00:00.000Z"
    write_jsonl(
        tmp_path / "masque00-0000.jsonl",
        [
            {"type": "custom-title", "customTitle": "Réunion à Villefictive"},
            {
                "type": "user",
                "timestamp": ts,
                "message": {
                    "content": "J'habite VILLEFICTIVE, quartier Villefictive-Est."
                },
            },
            {
                "type": "assistant",
                "timestamp": ts,
                "message": {
                    "content": [
                        {
                            "type": "text",
                            # Écrit dans une commande : « \n » en toutes lettres,
                            # collé au mot, qui ne commence donc pas un mot.
                            "text": r"Noté : villefictive, écrit printf '\nVillefictive'.",
                        }
                    ]
                },
            },
        ],
    )
    out = tmp_path / "out"

    assert (
        ec.main(["--member", MEMBER, "--dest", str(out), "--source", str(tmp_path)])
        == 0
    )

    (written,) = out.iterdir()
    text = written.read_text(encoding="utf-8")
    assert "villefictive" not in text.lower()
    assert "villefictive" not in written.name
    assert "# Réunion à [retiré]" in text
    assert "J'habite [retiré], quartier [retiré]-Est." in text
    output = capsys.readouterr().out
    assert str(mask_file) in output
    assert "5 mot(s) masqué(s)" in output


def test_without_mask_file_nothing_is_masked(
    conversation_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"

    assert (
        ec.main(["--member", MEMBER, "--dest", str(out), "--source", str(tmp_path)])
        == 0
    )

    (written,) = out.iterdir()
    assert "[retiré]" not in written.read_text(encoding="utf-8")
    assert "Aucune liste de mots à masquer" in capsys.readouterr().out


def redacted(text: str, words: list[str] | None = None) -> tuple[str, int, int]:
    """Nettoie un texte seul, comme l'export le fait pour chaque ligne."""
    conversation = ec.Conversation("id", "titre", "", "", [ec.Block("x", "", [text])])
    links, masked = redaction.redact(conversation, words or [])
    return conversation.blocks[0].lines[0], links, masked


@pytest.mark.parametrize(
    "link",
    [
        # Google Cloud Storage, ancienne signature (encore la valeur par défaut
        # de la bibliothèque Python de Google).
        (
            "https://storage.googleapis.com/b/o.pdf?Expires=1700000000"
            "&GoogleAccessId=sa%40p.iam.gserviceaccount.com&Signature=AbC%2Bxyz"
        ),
        # Amazon S3, ancienne signature : identifiant de clé en clair.
        "https://b.s3.amazonaws.com/f.pdf?AWSAccessKeyId=FAUSSECLE&Expires=1&Signature=x",
        # Amazon CloudFront.
        "https://d111.cloudfront.net/f.pdf?Expires=1&Signature=x&Key-Pair-Id=K2FAUX",
        # Azure, lien copié depuis du HTML ou du XML.
        "https://compte.blob.core.windows.net/c/d.txt?sv=2024&amp;sig=SIGNATURE",
    ],
)
def test_other_signed_link_formats_are_removed(link: str) -> None:
    text, links, _ = redacted(f"Lien : {link} fin")

    assert text == "Lien : lien-signe-retire-de-l-archive fin"
    assert links == 1


def test_longer_expression_is_masked_before_shorter_word() -> None:
    # Ordre naturel d'une liste : le prénom seul, puis le nom complet.
    text, _, masked = redacted(
        "Rendez-vous avec Marie Dupont, puis Marie.", ["Marie", "Marie Dupont"]
    )

    assert text == "Rendez-vous avec [retiré], puis [retiré]."
    assert masked == 2


def test_a_masked_name_is_also_masked_in_its_file_name_form() -> None:
    """Relecture des corrections d'une revue de sécurité : un
    ancien nom de fichier contient le titre sous la forme « jean-dupont ». Le
    refus de l'export fait renommer ce fichier avec `git mv`, commande que
    l'export suivant archive : le mot de la liste masque aussi cette forme."""
    fake = Faker("fr_FR")
    fake.seed_instance(140)
    name = str(fake.name())
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore")
    form = re.sub(r"[^a-z0-9]+", "-", ascii_name.decode("ascii").lower()).strip("-")
    assert form != name.lower()

    text, _, masked = redacted(
        f"git mv docs/archives/conversations/2026-10-20_rdv-{form}_abcd1234.md x",
        [name],
    )

    assert form not in text.lower()
    assert "2026-10-20_rdv-[retiré]_abcd1234.md" in text
    assert masked == 1
