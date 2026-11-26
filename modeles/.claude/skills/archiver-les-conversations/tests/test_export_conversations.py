"""Tests de l'export des conversations, sur une conversation fictive."""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import UTC, datetime, timedelta
from pathlib import Path

import export_conversations as ec
import pytest
from conftest import MEMBER, SIGNED_S3, write_jsonl
from faker import Faker

# Dossier personnel vide pour chaque test de ce fichier (`empty_home`,
# conftest.py).
pytestmark = pytest.mark.usefixtures("empty_home")


def test_export_shows_folders_read(
    conversation_file: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    code = ec.main(["--member", MEMBER, "--dest", str(out), "--source", str(tmp_path)])

    assert code == 0
    # Le dossier lu figure sur sa propre ligne, et pas seulement dans le
    # chemin du dossier d'arrivée (qui est à l'intérieur).
    lines = capsys.readouterr().out.splitlines()
    assert any(str(tmp_path) in line and str(out) not in line for line in lines)
    assert [p.name for p in out.iterdir()] == ["2026-11-09_abcdef12.md"]


def test_missing_source_folder_is_an_error(tmp_path: Path) -> None:
    out = tmp_path / "out"
    code = ec.main(
        ["--member", MEMBER, "--dest", str(out), "--source", str(tmp_path / "absent")]
    )

    assert code == 1
    assert not out.exists()


def test_export_keeps_exchanges_and_drops_internal_content(
    conversation_file: Path, tmp_path: Path
) -> None:
    conversation = ec.read_conversation(conversation_file, MEMBER)
    assert conversation is not None
    written = ec.export(conversation, MEMBER, tmp_path / "out")

    assert [p.name for p in written] == ["2026-11-09_abcdef12.md"]
    text = written[0].read_text(encoding="utf-8")
    for kept in [
        "# Réglage de l'équipe",
        "Peux-tu vérifier la CI ?",
        "Je regarde.",
        "`git status`",
        "`docs/a.md`",
        "Mets en pause",
        "C'est en pause.",
        f"## {MEMBER} — 2026-11-09 10:00 UTC",
    ]:
        assert kept in text, kept
    for dropped in [
        "RAPPEL INTERNE",
        "META",
        "RAISONNEMENT INTERNE",
        "CONTENU ÉCRIT",
        "RÉSULTAT DE COMMANDE",
        "FIN DE TÂCHE",
        "SOUS-AGENT",
    ]:
        assert dropped not in text, dropped


def test_an_archived_conversation_keeps_its_name_when_its_title_changes(
    conversation_file: Path, tmp_path: Path
) -> None:
    """Noms stables : la même conversation, archivée sur deux
    branches de la pile, doit garder le même nom pour fusionner sans doublon.
    L'archive existante est mise à jour sous son nom ; les autres restent."""
    dest = tmp_path / "out"
    dest.mkdir()
    (dest / "2026-11-01_ancien-titre_abcdef12.md").write_text(
        "ancien", encoding="utf-8"
    )
    (dest / "2026-11-01_autre_99999999.md").write_text("autre", encoding="utf-8")

    conversation = ec.read_conversation(conversation_file, MEMBER)
    assert conversation is not None
    ec.export(conversation, MEMBER, dest)

    names = sorted(p.name for p in dest.iterdir())
    assert names == [
        "2026-11-01_ancien-titre_abcdef12.md",
        "2026-11-01_autre_99999999.md",
    ]
    text = (dest / "2026-11-01_ancien-titre_abcdef12.md").read_text(encoding="utf-8")
    assert text.startswith("# Réglage de l'équipe")
    assert (dest / "2026-11-01_autre_99999999.md").read_text(encoding="utf-8") == (
        "autre"
    )


def exchanges(count: int) -> list[dict[str, object]]:
    """Échanges fictifs, un par minute à partir de 10:00."""
    return [
        {
            "type": "user" if i % 2 == 0 else "assistant",
            "timestamp": f"2026-11-12T10:{i:02d}:00.000Z",
            "message": {
                "content": f"message {i}"
                if i % 2 == 0
                else [{"type": "text", "text": f"réponse {i}"}]
            },
        }
        for i in range(count)
    ]


@pytest.mark.parametrize("partial_first", [True, False])
def test_same_session_in_two_folders_keeps_most_complete(
    tmp_path: Path, partial_first: bool
) -> None:
    # Conversation passée du dossier principal à une copie de travail : la copie
    # garde un fichier partiel du même nom, arrêté au moment du passage, tandis
    # que Claude Code continue d'écrire dans le fichier du dossier principal.
    complete = tmp_path / "principal"
    partial = tmp_path / "copie"
    complete.mkdir()
    partial.mkdir()
    write_jsonl(complete / "70b8db31-0000.jsonl", exchanges(10))
    write_jsonl(partial / "70b8db31-0000.jsonl", exchanges(4))
    sources = [partial, complete] if partial_first else [complete, partial]
    out = tmp_path / "out"

    code = ec.main(
        ["--member", MEMBER, "--dest", str(out)]
        + [arg for source in sources for arg in ("--source", str(source))]
    )

    assert code == 0
    (written,) = out.iterdir()
    text = written.read_text(encoding="utf-8")
    assert "message 8" in text
    assert "réponse 9" in text


def test_different_sessions_are_all_exported(tmp_path: Path) -> None:
    first = tmp_path / "principal"
    second = tmp_path / "copie"
    first.mkdir()
    second.mkdir()
    write_jsonl(first / "aaaaaaaa-0000.jsonl", exchanges(4))
    write_jsonl(second / "bbbbbbbb-0000.jsonl", exchanges(2))
    out = tmp_path / "out"

    code = ec.main(
        ["--member", MEMBER, "--dest", str(out)]
        + ["--source", str(first), "--source", str(second)]
    )

    assert code == 0
    assert sorted(p.name for p in out.iterdir()) == [
        "2026-11-12_aaaaaaaa.md",
        "2026-11-12_bbbbbbbb.md",
    ]


def test_long_conversation_is_split_under_size_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ec, "MAX_PART_BYTES", 2_000)
    entries: list[dict[str, object]] = [
        {
            "type": "user" if i % 2 == 0 else "assistant",
            "timestamp": f"2026-11-09T10:{i:02d}:00.000Z",
            "message": {
                "content": "x" * 500
                if i % 2 == 0
                else [{"type": "text", "text": "y" * 500}]
            },
        }
        for i in range(20)
    ]
    path = write_jsonl(tmp_path / "longue000-0000.jsonl", entries)
    conversation = ec.read_conversation(path, MEMBER)
    assert conversation is not None

    written = ec.export(conversation, MEMBER, tmp_path / "out")

    assert len(written) > 1
    # La première partie garde le nom de la conversation (une autre branche qui
    # l'a modifiée fusionne sans conflit) ; les suivantes sont numérotées.
    assert written[0].name == "2026-11-09_longue00.md"
    assert [p.name for p in written[1:]] == [
        f"2026-11-09_longue00_partie-{n}.md" for n in range(2, len(written) + 1)
    ]
    assert all(p.stat().st_size <= 2_000 for p in written)
    joined = "".join(p.read_text(encoding="utf-8") for p in written)
    assert joined.count("x" * 500) == 10
    assert joined.count("y" * 500) == 10


def test_empty_or_unreadable_file_gives_no_export(tmp_path: Path) -> None:
    path = tmp_path / "vide0000-0000.jsonl"
    path.write_text('pas du json\n{"type": "api-request"}\n', encoding="utf-8")
    assert ec.read_conversation(path, MEMBER) is None


def test_export_has_no_trailing_whitespace(tmp_path: Path) -> None:
    # Le hook trailing-whitespace refuserait le commit des exports.
    path = write_jsonl(
        tmp_path / "espaces0-0000.jsonl",
        [
            {
                "type": "user",
                "timestamp": "2026-11-09T10:00:00.000Z",
                "message": {"content": "ligne avec espaces   \nsuite\t"},
            }
        ],
    )
    conversation = ec.read_conversation(path, MEMBER)
    assert conversation is not None
    (written,) = ec.export(conversation, MEMBER, tmp_path / "out")
    lines = written.read_text(encoding="utf-8").splitlines()
    assert all(line == line.rstrip() for line in lines)


# --- Sous-agents -------------------------------------------------------------
#
# Claude Code range la trace d'un sous-agent à côté de sa conversation, dans
# `<conversation>/subagents/agent-<id>.jsonl`. Dans la conversation, le résultat
# du lancement porte l'identifiant du sous-agent (`toolUseResult.agentId`).

SESSION = "cafe0123-4567-89ab-cdef-0123456789ab"
AGENT_ID = "a1b2c3d4e5f6a7b8c"
DESCRIPTION = "Chercher les usages de tenant_id"
MODEL = "claude-haiku-5-5"


def agent_launch(
    agent_id: str, description: str = DESCRIPTION
) -> list[dict[str, object]]:
    """Lancement d'un sous-agent dans la conversation, puis son résultat."""
    return [
        {
            "type": "assistant",
            "timestamp": "2026-11-14T09:01:00.000Z",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": "toolu_1",
                        "name": "Agent",
                        "input": {
                            "description": description,
                            "prompt": "Consigne",
                            "subagent_type": "Explore",
                        },
                    }
                ]
            },
        },
        {
            "type": "user",
            "timestamp": "2026-11-14T09:05:00.000Z",
            "message": {
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "toolu_1",
                        "content": [{"type": "text", "text": "RAPPORT RENDU"}],
                    }
                ]
            },
            "toolUseResult": {
                "agentId": agent_id,
                "description": description,
                "prompt": "Consigne",
                "resolvedModel": MODEL,
                "status": "completed",
            },
        },
    ]


def parent_conversation(
    folder: Path, agent_id: str = AGENT_ID, description: str = DESCRIPTION
) -> Path:
    """Conversation fictive qui lance un sous-agent, puis continue."""
    folder.mkdir(parents=True, exist_ok=True)
    return write_jsonl(
        folder / f"{SESSION}.jsonl",
        [
            {"type": "custom-title", "customTitle": "Recherche dans le code"},
            {
                "type": "user",
                "timestamp": "2026-11-14T09:00:00.000Z",
                "message": {"content": "Où est utilisé tenant_id ?"},
            },
            *agent_launch(agent_id, description),
            {
                "type": "assistant",
                "timestamp": "2026-11-14T09:06:00.000Z",
                "message": {"content": [{"type": "text", "text": "Trois usages."}]},
            },
        ],
    )


def subagent_trace(
    folder: Path, agent_id: str = AGENT_ID, report: str = "Rapport : trois usages."
) -> Path:
    """Trace fictive d'un sous-agent, rangée comme le fait Claude Code."""
    traces = folder / SESSION / "subagents"
    traces.mkdir(parents=True, exist_ok=True)
    common = {"isSidechain": True, "agentId": agent_id, "sessionId": SESSION}
    return write_jsonl(
        traces / f"agent-{agent_id}.jsonl",
        [
            {
                **common,
                "type": "user",
                "timestamp": "2026-11-14T09:01:05.000Z",
                "message": {
                    "role": "user",
                    "content": "Trouve les usages de tenant_id.",
                },
            },
            {
                **common,
                "type": "assistant",
                "timestamp": "2026-11-14T09:02:00.000Z",
                "message": {
                    "content": [
                        {"type": "thinking", "thinking": "RAISONNEMENT DU SOUS-AGENT"},
                        {"type": "text", "text": "Je cherche."},
                        {
                            "type": "tool_use",
                            "name": "Grep",
                            "input": {"pattern": "tenant_id"},
                        },
                    ]
                },
            },
            {
                **common,
                "type": "user",
                "timestamp": "2026-11-14T09:03:00.000Z",
                "message": {
                    "content": [
                        {"type": "tool_result", "content": "RÉSULTAT DU SOUS-AGENT"}
                    ]
                },
            },
            {
                **common,
                "type": "assistant",
                "timestamp": "2026-11-14T09:04:00.000Z",
                "message": {"content": [{"type": "text", "text": report}]},
            },
        ],
    )


def run_export(*sources: Path, dest: Path, extra: list[str] | None = None) -> int:
    return ec.main(
        ["--member", MEMBER, "--dest", str(dest)]
        + [arg for source in sources for arg in ("--source", str(source))]
        + (extra or [])
    )


PARENT_FILE = "2026-11-14_cafe0123.md"
SUBAGENT_FILE = f"2026-11-14_cafe0123_sous-agent-{AGENT_ID}.md"


def test_subagent_work_is_exported_next_to_its_conversation(tmp_path: Path) -> None:
    source = tmp_path / "conversations"
    parent_conversation(source)
    subagent_trace(source)
    out = tmp_path / "out"

    assert run_export(source, dest=out) == 0

    assert sorted(p.name for p in out.iterdir()) == [PARENT_FILE, SUBAGENT_FILE]
    text = (out / SUBAGENT_FILE).read_text(encoding="utf-8")
    for kept in [
        f"# Sous-agent : {DESCRIPTION}",
        "## Claude (consigne) — 2026-11-14 09:01 UTC",
        "Trouve les usages de tenant_id.",
        "## Sous-agent — 2026-11-14 09:02 UTC",
        "Je cherche.",
        "> Outil `Grep`",
        "Rapport : trois usages.",
        # D'où il vient : sa conversation et le modèle qui l'a fait tourner.
        SESSION,
        "Recherche dans le code",
        MODEL,
    ]:
        assert kept in text, kept
    for dropped in ["RAISONNEMENT DU SOUS-AGENT", "RÉSULTAT DU SOUS-AGENT"]:
        assert dropped not in text, dropped


def test_conversation_links_each_subagent_where_it_was_launched(
    tmp_path: Path,
) -> None:
    source = tmp_path / "conversations"
    parent_conversation(source)
    subagent_trace(source)
    out = tmp_path / "out"

    assert run_export(source, dest=out) == 0

    text = (out / PARENT_FILE).read_text(encoding="utf-8")
    link = next(line for line in text.splitlines() if f"`{AGENT_ID}`" in line)
    assert SUBAGENT_FILE in link
    assert DESCRIPTION in link
    # Au moment du lancement : après l'appel, avant la suite de la conversation.
    assert (
        text.index("> Outil `Agent`") < text.index(link) < text.index("Trois usages.")
    )
    # Le rapport rendu à Claude est un résultat d'outil : jamais dans l'export.
    assert "RAPPORT RENDU" not in text


def test_missing_subagent_trace_is_reported_without_failing(tmp_path: Path) -> None:
    # Trace effacée du poste, ou conversation copiée d'un autre poste.
    source = tmp_path / "conversations"
    parent_conversation(source)
    out = tmp_path / "out"

    assert run_export(source, dest=out) == 0

    assert [p.name for p in out.iterdir()] == [PARENT_FILE]
    text = (out / PARENT_FILE).read_text(encoding="utf-8")
    link = next(line for line in text.splitlines() if f"`{AGENT_ID}`" in line)
    assert "trace absente du poste" in link


def test_subagent_export_is_redacted_like_its_conversation(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mask_file = Path.home() / ".claude" / "projet-mots-a-masquer.txt"
    mask_file.parent.mkdir()
    mask_file.write_text("Villefictive\n", encoding="utf-8")
    source = tmp_path / "conversations"
    description = "Chercher Villefictive"
    parent_conversation(source, description=description)
    subagent_trace(source, report=f"Vu à Villefictive : {SIGNED_S3}")
    out = tmp_path / "out"

    assert run_export(source, dest=out) == 0

    files = sorted(out.iterdir())
    assert len(files) == 2
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "villefictive" not in text.lower(), path.name
        assert "villefictive" not in path.name.lower()
        assert "X-Amz" not in text
    subagent_text = next(p for p in files if "sous-agent" in p.name).read_text(
        encoding="utf-8"
    )
    assert "Vu à [retiré] : lien-signe-retire-de-l-archive" in subagent_text
    assert "1 lien(s) signé(s) retiré(s)" in capsys.readouterr().out


def test_subagents_come_from_the_copy_that_is_kept(tmp_path: Path) -> None:
    # Conversation passée du dossier principal à une copie de travail : seule la
    # copie la plus complète est exportée, avec les sous-agents de son dossier.
    complete = tmp_path / "principal"
    partial = tmp_path / "copie"
    parent_conversation(complete)
    subagent_trace(complete, report="Rapport complet.")
    partial.mkdir()
    write_jsonl(
        partial / f"{SESSION}.jsonl",
        [
            {
                "type": "user",
                "timestamp": "2026-11-14T09:00:00.000Z",
                "message": {"content": "Où est utilisé tenant_id ?"},
            },
            *agent_launch(AGENT_ID),
        ],
    )
    subagent_trace(partial, report="Rapport partiel.")
    out = tmp_path / "out"

    assert run_export(partial, complete, dest=out) == 0

    subagent_text = (out / SUBAGENT_FILE).read_text(encoding="utf-8")
    assert "Rapport complet." in subagent_text
    assert "Rapport partiel." not in subagent_text


def test_session_option_also_exports_its_subagents(tmp_path: Path) -> None:
    source = tmp_path / "conversations"
    parent_conversation(source)
    subagent_trace(source)
    write_jsonl(source / "bbbbbbbb-0000.jsonl", exchanges(2))
    out = tmp_path / "out"

    assert run_export(source, dest=out, extra=["--session", "cafe0123"]) == 0

    assert sorted(p.name for p in out.iterdir()) == [PARENT_FILE, SUBAGENT_FILE]


def test_export_deletes_nothing(tmp_path: Path) -> None:
    """Rien n'est plus effacé : le fichier d'un sous-agent resté d'un
    ancien export, ou dont la trace a disparu du poste, reste en place plutôt
    que de faire un conflit avec une branche qui l'a modifié."""
    source = tmp_path / "conversations"
    parent_conversation(source)
    subagent_trace(source)
    out = tmp_path / "out"
    out.mkdir()
    stale = out / f"2026-11-01_ancien-titre_cafe0123_sous-agent-{AGENT_ID}.md"
    stale.write_text("ancien", encoding="utf-8")

    assert run_export(source, dest=out) == 0
    assert run_export(source, dest=out) == 0

    assert sorted(p.name for p in out.iterdir()) == sorted(
        [stale.name, PARENT_FILE, SUBAGENT_FILE]
    )
    assert stale.read_text(encoding="utf-8") == "ancien"


def test_a_conversation_split_before_the_change_keeps_its_numbered_parts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une conversation déjà découpée en `_partie-1`, `_partie-2` garde ces noms."""
    monkeypatch.setattr(ec, "MAX_PART_BYTES", 2_000)
    path = write_jsonl(tmp_path / "longue000-0000.jsonl", exchanges(40))
    out = tmp_path / "out"
    out.mkdir()
    for index in (1, 2):
        (out / f"2026-11-01_ancienne_longue00_partie-{index}.md").write_text(
            "ancien", encoding="utf-8"
        )
    conversation = ec.read_conversation(path, MEMBER)
    assert conversation is not None

    written = ec.export(conversation, MEMBER, out)

    assert len(written) >= 2
    assert [p.name for p in written] == [
        f"2026-11-01_ancienne_longue00_partie-{n}.md"
        for n in range(1, len(written) + 1)
    ]


@pytest.mark.parametrize(
    "agent_id",
    # Les vrais identifiants : minuscules et chiffres. Une majuscule désignerait
    # sous Windows le même fichier qu'en minuscules ; un « _ » ferait passer le
    # fichier pour celui d'une autre conversation (relevé par une revue de sécurité).
    ["../../hors-du-dossier", "a/b", "", "a" * 200, "x_aaaaaaaa", "ABCDEF"],
)
def test_unusable_subagent_id_never_becomes_a_file_name(
    tmp_path: Path, agent_id: str
) -> None:
    # L'identifiant vient d'un fichier lu sur le poste : il ne doit jamais faire
    # écrire ou lire en dehors des dossiers prévus.
    source = tmp_path / "conversations"
    parent_conversation(source, agent_id=agent_id)
    out = tmp_path / "out"

    assert run_export(source, dest=out) == 0

    assert [p.name for p in out.iterdir()] == [PARENT_FILE]
    assert not (tmp_path / "hors-du-dossier.md").exists()
    text = (out / PARENT_FILE).read_text(encoding="utf-8")
    assert "identifiant de sous-agent illisible" in text


# --- Corrections relevées par une revue de sécurité ----------------------------


def test_null_character_cannot_hide_a_masked_word_or_a_signed_link(
    tmp_path: Path,
) -> None:
    # Un caractère nul au milieu d'un mot (texte collé depuis un PDF, par
    # exemple) ne doit pas le faire échapper au nettoyage, puis réapparaître.
    mask_file = Path.home() / ".claude" / "projet-mots-a-masquer.txt"
    mask_file.parent.mkdir()
    mask_file.write_text("Villefictive\n", encoding="utf-8")
    hidden_link = SIGNED_S3.replace("X-Amz", "X-Am\x00z")
    write_jsonl(
        tmp_path / "nul00000-0000.jsonl",
        [
            {
                "type": "user",
                "timestamp": "2026-11-14T10:00:00.000Z",
                "message": {"content": f"J'habite Ville\x00fictive : {hidden_link}"},
            }
        ],
    )
    out = tmp_path / "out"

    assert run_export(tmp_path, dest=out) == 0

    (written,) = out.iterdir()
    text = written.read_text(encoding="utf-8")
    assert "villefictive" not in text.lower()
    assert "X-Amz" not in text
    assert "\x00" not in text
    assert "J'habite [retiré] : lien-signe-retire-de-l-archive" in text


def test_conversation_text_cannot_imitate_a_subagent_link(tmp_path: Path) -> None:
    source = tmp_path / "conversations"
    parent = parent_conversation(source)
    subagent_trace(source)
    entries = [
        json.loads(line) for line in parent.read_text(encoding="utf-8").splitlines()
    ]
    entries.append(
        {
            "type": "user",
            "timestamp": "2026-11-14T09:07:00.000Z",
            "message": {"content": f"Texte \x00{AGENT_ID}\x00 et \x00autre\x00 fin"},
        }
    )
    write_jsonl(parent, entries)
    out = tmp_path / "out"

    assert run_export(source, dest=out) == 0

    text = (out / PARENT_FILE).read_text(encoding="utf-8")
    # Seule la ligne de lancement donne le fichier ; le texte reste le texte.
    assert text.count(SUBAGENT_FILE) == 1
    assert f"Texte {AGENT_ID} et autre fin" in text
    assert "trace absente du poste" not in text


def test_subagent_header_is_cleaned_like_the_rest(tmp_path: Path) -> None:
    mask_file = Path.home() / ".claude" / "projet-mots-a-masquer.txt"
    mask_file.parent.mkdir()
    mask_file.write_text("Villefictive\n", encoding="utf-8")
    source = tmp_path / "conversations"
    parent = parent_conversation(source, description="Chercher\x00 ici")
    text = parent.read_text(encoding="utf-8").replace(MODEL, "modele-Villefictive")
    parent.write_text(text, encoding="utf-8")
    subagent_trace(source)
    out = tmp_path / "out"

    assert run_export(source, dest=out) == 0

    subagent_file = next(p for p in out.iterdir() if "sous-agent" in p.name)
    subagent_text = subagent_file.read_text(encoding="utf-8")
    assert "\x00" not in subagent_text
    assert "villefictive" not in subagent_text.lower()
    assert "# Sous-agent : Chercher ici" in subagent_text


def test_export_never_deletes_the_files_of_another_conversation(
    tmp_path: Path,
) -> None:
    # Le titre d'une autre conversation peut commencer comme l'identifiant de
    # celle-ci (« /rename cafe0123 suite ») : son fichier, et celui de son
    # sous-agent, doivent rester.
    source = tmp_path / "conversations"
    parent_conversation(source)
    subagent_trace(source)
    out = tmp_path / "out"
    out.mkdir()
    others = [
        "2026-11-13_cafe0123-suite_11111111.md",
        "2026-11-13_cafe0123-suite_11111111_sous-agent-a0b1c2.md",
        "2026-11-13_cafe0123-suite_11111111_partie-2.md",
        "notes_cafe0123.md",
    ]
    for name in others:
        (out / name).write_text("autre", encoding="utf-8")

    assert run_export(source, dest=out) == 0

    assert sorted(p.name for p in out.iterdir()) == sorted(
        [*others, PARENT_FILE, SUBAGENT_FILE]
    )


# --- Bilan de l'export et conversations encore actives ---


def simple_conversation(folder: Path, session: str, title: str, last: datetime) -> Path:
    """Une conversation fictive d'un échange, dont le dernier message date de
    `last`."""
    folder.mkdir(parents=True, exist_ok=True)
    at = last.isoformat().replace("+00:00", "Z")
    return write_jsonl(
        folder / f"{session}.jsonl",
        [
            {"type": "custom-title", "customTitle": title},
            {"type": "user", "timestamp": at, "message": {"content": "Question"}},
            {
                "type": "assistant",
                "timestamp": at,
                "message": {"content": [{"type": "text", "text": "Réponse."}]},
            },
        ],
    )


def test_report_names_only_what_changed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source, dest = tmp_path / "conversations", tmp_path / "archives"
    old = datetime(2026, 11, 1, 10, 0, tzinfo=UTC)
    simple_conversation(source, "aaaa0000", "Inchangee", old)
    renamed = simple_conversation(source, "bbbb0000", "Ancien titre", old)
    growing = simple_conversation(source, "cccc0000", "Qui continue", old)
    run_export(source, dest=dest)
    capsys.readouterr()

    # Titre changé, conversation qui continue, nouvelle conversation.
    renamed.write_text(
        renamed.read_text(encoding="utf-8").replace("Ancien titre", "Nouveau titre"),
        encoding="utf-8",
    )
    with growing.open("a", encoding="utf-8") as handle:
        handle.write(
            json.dumps(
                {
                    "type": "user",
                    "timestamp": "2026-11-01T11:00:00Z",
                    "message": {"content": "Encore une question"},
                }
            )
            + "\n"
        )
    simple_conversation(source, "dddd0000", "Toute neuve", old)
    run_export(source, dest=dest)

    output = capsys.readouterr().out
    # Le titre changé ne renomme plus le fichier : sa conversation est
    # mise à jour sous son nom, rien n'est retiré.
    assert "Bilan : 1 nouveau(x), 2 mis à jour, 1 inchangé(s), 0 retiré(s)" in output
    assert "Nouveau : 2026-11-01_dddd0000.md" in output
    assert "Mis à jour : 2026-11-01_bbbb0000.md" in output
    assert "Mis à jour : 2026-11-01_cccc0000.md" in output
    assert "Retiré" not in output
    assert "aaaa0000" not in output.split("Bilan")[1]


def test_a_conversation_with_a_recent_message_is_reported_as_active(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "conversations"
    now = datetime.now(UTC)
    simple_conversation(source, "aaaa0000", "En cours", now - timedelta(minutes=10))
    simple_conversation(source, "bbbb0000", "Finie", now - timedelta(hours=20))

    run_export(source, dest=tmp_path / "archives")

    output = capsys.readouterr().out
    assert "peut-être encore en cours" in output
    assert "« En cours » (aaaa0000)" in output
    assert "Finie" not in output


def test_no_active_conversation_no_warning(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "conversations"
    simple_conversation(
        source, "aaaa0000", "Finie", datetime.now(UTC) - timedelta(minutes=31)
    )

    run_export(source, dest=tmp_path / "archives")

    assert "encore en cours" not in capsys.readouterr().out


# --- Corrections relevées par une revue de sécurité des noms stables ---------
#
# Avec les noms stables, une conversation archivée garde son nom et l'export
# n'efface plus rien. Ajouter un nom à la liste de mots, puis relancer l'export,
# ne suffisait donc plus à le faire disparaître de l'archive.


def fictional_name() -> str:
    """Un nom fictif (Faker, fr_FR), toujours le même d'un lancement à l'autre."""
    fake = Faker("fr_FR")
    fake.seed_instance(140)
    return str(fake.name())


def old_file_name_form(text: str) -> str:
    """Un texte sous la forme qu'avaient les titres dans les noms de fichier
    avant les noms stables : minuscules, sans accent, tirets entre les mots."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.decode("ascii").lower()).strip("-")


def mask(word: str) -> None:
    """Liste de mots à masquer du poste, dans le dossier personnel du test."""
    path = Path.home() / ".claude" / "projet-mots-a-masquer.txt"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"{word}\n", encoding="utf-8")


def test_a_kept_name_holding_a_masked_word_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Une conversation archivée avant les noms stables garde son ancien nom, qui
    contient son titre : un nom ajouté ensuite à la liste y resterait. L'export
    refuse, sans rien écrire et sans afficher ni le mot ni le nom du fichier."""
    name = fictional_name()
    source = tmp_path / "conversations"
    when = datetime(2026, 11, 10, 9, 0, tzinfo=UTC)
    simple_conversation(source, "abcd1234", f"Appel {name}", when)
    out = tmp_path / "out"
    out.mkdir()
    kept = out / f"2026-11-10_appel-{old_file_name_form(name)}_abcd1234.md"
    kept.write_text(f"# Appel {name}\n", encoding="utf-8")
    other = out / "2026-11-01_autre_99999999.md"
    other.write_text("Autre conversation.\n", encoding="utf-8")
    mask(name)

    assert run_export(source, dest=out) == 1

    assert sorted(p.name for p in out.iterdir()) == sorted([kept.name, other.name])
    assert kept.read_text(encoding="utf-8") == f"# Appel {name}\n"
    captured = capsys.readouterr()
    shown = (captured.out + captured.err).lower()
    assert "abcd1234" in captured.err
    assert "git mv" in captured.err
    assert name.lower() not in shown
    assert old_file_name_form(name) not in shown


def test_a_title_cut_inside_a_masked_word_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Relecture des corrections d'une revue de sécurité : les
    anciens titres étaient coupés à 60 caractères. Un nom coupé en fin de titre
    n'y figure pas en entier, mais son début suffit à le reconnaître : refus."""
    name = fictional_name()
    title = f"Préparation du rendez-vous de suivi annuel avec {name}"
    cut = old_file_name_form(title)[:60].strip("-")
    form = old_file_name_form(name)
    assert form not in cut
    assert any(cut.endswith(form[:n]) for n in range(4, len(form)))
    source = tmp_path / "conversations"
    simple_conversation(source, "abcd1234", title, datetime(2026, 11, 10, tzinfo=UTC))
    out = tmp_path / "out"
    out.mkdir()
    kept = out / f"2026-11-10_{cut}_abcd1234.md"
    kept.write_text("# Ancien export\n", encoding="utf-8")
    mask(name)

    assert run_export(source, dest=out) == 1

    assert [p.name for p in out.iterdir()] == [kept.name]
    assert cut not in capsys.readouterr().err


def test_a_masked_word_only_in_the_text_is_not_refused(tmp_path: Path) -> None:
    """Le refus ne vaut que pour le nom du fichier : dans le texte, le mot est
    masqué par la relance de l'export, comme avant."""
    name = fictional_name()
    source = tmp_path / "conversations"
    when = datetime(2026, 11, 10, 9, 0, tzinfo=UTC)
    simple_conversation(source, "abcd1234", f"Appel {name}", when)
    out = tmp_path / "out"
    out.mkdir()
    kept = out / "2026-11-10_appel_abcd1234.md"
    kept.write_text(f"# Appel {name}\n", encoding="utf-8")
    mask(name)

    assert run_export(source, dest=out) == 0

    assert [p.name for p in out.iterdir()] == [kept.name]
    text = kept.read_text(encoding="utf-8")
    assert name not in text
    assert text.startswith("# Appel [retiré]")


def test_files_the_export_no_longer_rewrites_are_named_and_checked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Le fichier d'un sous-agent disparu du poste, une partie en trop : l'export
    ne les réécrit plus et ne les nommait nulle part, donc ni la vérification
    des données personnelles ni la relance de l'export ne les voyaient. Le
    bilan les nomme, et signale celui qui contient un mot de la liste ; les
    fichiers d'une conversation qui n'est pas exportée n'y figurent pas."""
    name = fictional_name()
    source = tmp_path / "conversations"
    when = datetime(2026, 11, 10, 9, 0, tzinfo=UTC)
    simple_conversation(source, "abcd1234", "Appel", when)
    out = tmp_path / "out"
    out.mkdir()
    orphan = out / "2026-11-10_abcd1234_sous-agent-a1b2c3d4.md"
    orphan.write_text(f"Le dossier de {name}.\n", encoding="utf-8")
    extra = out / "2026-11-10_abcd1234_partie-3.md"
    extra.write_text("Suite sans nom.\n", encoding="utf-8")
    other = out / "2026-11-01_autre_99999999.md"
    other.write_text(f"Le dossier de {name}.\n", encoding="utf-8")
    mask(name)

    assert run_export(source, dest=out) == 0

    output = capsys.readouterr().out
    assert f"Non réécrit : {extra.name}\n" in output
    assert f"Non réécrit : {orphan.name} (contient un mot de la liste" in output
    assert other.name not in output
    assert name not in output
    assert orphan.read_text(encoding="utf-8") == f"Le dossier de {name}.\n"
