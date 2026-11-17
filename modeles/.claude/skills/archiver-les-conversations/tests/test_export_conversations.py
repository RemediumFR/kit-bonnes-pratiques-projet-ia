"""Tests de l'export des conversations, sur une conversation fictive."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import export_conversations as ec
import pytest

MEMBER = "Camille"


def claude_folder_name(path: Path) -> str:
    """Nom du dossier où Claude Code range les conversations lancées dans `path`.

    Règle de Claude Code : chaque caractère autre qu'une lettre ou un chiffre du
    chemin devient « - ».
    """
    return re.sub(r"[^A-Za-z0-9]", "-", str(path.resolve()))


def git(*args: str) -> None:
    """Lance Git pour préparer un dépôt de test."""
    executable = shutil.which("git")
    assert executable is not None, "Git est nécessaire à ces tests"
    # Arguments fixes écrits dans le test, sans shell : rien d'extérieur ne peut
    # modifier la commande (règle ruff S603 levée pour cette ligne).
    subprocess.run([executable, *args], check=True, capture_output=True)  # noqa: S603


@pytest.fixture
def fake_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Dossier personnel fictif, et Git isolé de la configuration du poste."""
    home = tmp_path / "maison"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    # Git ne lit ni la configuration du poste ni celle du membre (signature des
    # commits, crochets...), et ne remonte pas au-dessus du dossier de test.
    empty_config = tmp_path / "gitconfig-vide"
    empty_config.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    for variable in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{variable}_NAME", MEMBER)
        monkeypatch.setenv(f"{variable}_EMAIL", "camille@example.test")
    return home


@pytest.fixture(autouse=True)
def empty_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Dossier personnel vide pour chaque test : la liste de mots à masquer du
    poste (dans le dossier personnel) ne doit pas changer le résultat."""
    home = tmp_path / "maison-vide"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))


@dataclass
class FakeRepository:
    """Dépôt fictif : ses copies (dossier principal et copies de travail) et les
    dossiers de conversations qu'un export doit lire."""

    checkouts: dict[str, Path]
    expected_sources: list[Path]


@pytest.fixture
def repository(tmp_path: Path, fake_home: Path) -> FakeRepository:
    """Dépôt fictif avec deux copies de travail, et ses dossiers de conversations.

    Les dossiers de conversations sont ceux que Claude Code créerait : un pour le
    dossier principal, un par copie de travail, un pour une copie supprimée depuis,
    et un pour un autre projet du poste, qui ne doit pas être lu.
    """
    main = tmp_path / "Depot"
    git("init", "--quiet", str(main))
    git("-C", str(main), "commit", "--quiet", "--allow-empty", "-m", "initial")
    worktrees = main / ".claude" / "worktrees"
    first = worktrees / "premiere"
    second = worktrees / "seconde"
    git("-C", str(main), "worktree", "add", "--quiet", "-b", "premiere", str(first))
    git("-C", str(main), "worktree", "add", "--quiet", "-b", "seconde", str(second))

    projects = fake_home / ".claude" / "projects"
    expected = [
        projects / claude_folder_name(main),
        projects / claude_folder_name(first),
        projects / claude_folder_name(second),
        projects / (claude_folder_name(main) + "--claude-worktrees-supprimee"),
    ]
    for folder in [*expected, projects / claude_folder_name(tmp_path / "Autre")]:
        folder.mkdir(parents=True)
    return FakeRepository(
        checkouts={"main": main, "first": first, "second": second},
        expected_sources=expected,
    )


@pytest.mark.parametrize("start", ["main", "first", "second"])
def test_default_sources_cover_main_folder_and_all_worktrees(
    repository: FakeRepository, start: str
) -> None:
    # Le script est lancé depuis le dossier principal ou depuis une copie de
    # travail : il doit lire les mêmes dossiers dans tous les cas.
    sources = ec.default_source_dirs(repository.checkouts[start])

    assert sorted(sources) == sorted(repository.expected_sources)


def test_default_sources_outside_a_repository_is_an_error(
    tmp_path: Path, fake_home: Path
) -> None:
    outside = tmp_path / "pas-un-depot"
    outside.mkdir()
    with pytest.raises(RuntimeError):
        ec.default_source_dirs(outside)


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
    assert [p.name for p in out.iterdir()] == [
        "2026-11-09_reglage-de-l-equipe_abcdef12.md"
    ]


def test_missing_source_folder_is_an_error(tmp_path: Path) -> None:
    out = tmp_path / "out"
    code = ec.main(
        ["--member", MEMBER, "--dest", str(out), "--source", str(tmp_path / "absent")]
    )

    assert code == 1
    assert not out.exists()


def write_jsonl(path: Path, entries: list[dict[str, object]]) -> Path:
    path.write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n",
        encoding="utf-8",
    )
    return path


@pytest.fixture
def conversation_file(tmp_path: Path) -> Path:
    ts = "2026-11-09T10:00:00.000Z"
    entries: list[dict[str, object]] = [
        {"type": "custom-title", "customTitle": "Réglage de l'équipe"},
        {
            "type": "user",
            "timestamp": ts,
            "message": {
                "content": "<system-reminder>RAPPEL INTERNE</system-reminder>"
                "Peux-tu vérifier la CI ?"
            },
        },
        {
            "type": "user",
            "isMeta": True,
            "timestamp": ts,
            "message": {"content": "META"},
        },
        {
            "type": "assistant",
            "timestamp": "2026-11-09T10:01:00.000Z",
            "message": {
                "content": [
                    {"type": "thinking", "thinking": "RAISONNEMENT INTERNE"},
                    {"type": "text", "text": "Je regarde."},
                    {
                        "type": "tool_use",
                        "name": "Bash",
                        "input": {"command": "git status", "description": "État"},
                    },
                    {
                        "type": "tool_use",
                        "name": "Write",
                        "input": {"file_path": "docs/a.md", "content": "CONTENU ÉCRIT"},
                    },
                ]
            },
        },
        {
            "type": "user",
            "timestamp": "2026-11-09T10:02:00.000Z",
            "message": {
                "content": [{"type": "tool_result", "content": "RÉSULTAT DE COMMANDE"}]
            },
        },
        {
            "type": "attachment",
            "timestamp": "2026-11-09T10:03:00.000Z",
            "attachment": {
                "type": "queued_command",
                "prompt": "Mets en pause",
                "origin": "{'kind': 'human'}",
            },
        },
        {
            "type": "user",
            "timestamp": "2026-11-09T10:04:00.000Z",
            "message": {
                "content": "<task-notification>FIN DE TÂCHE</task-notification>"
            },
        },
        {
            "type": "assistant",
            "isSidechain": True,
            "timestamp": "2026-11-09T10:05:00.000Z",
            "message": {"content": [{"type": "text", "text": "SOUS-AGENT"}]},
        },
        {
            "type": "assistant",
            "timestamp": "2026-11-09T10:06:00.000Z",
            "message": {"content": [{"type": "text", "text": "C'est en pause."}]},
        },
    ]
    return write_jsonl(tmp_path / "abcdef12-3456.jsonl", entries)


def test_export_keeps_exchanges_and_drops_internal_content(
    conversation_file: Path, tmp_path: Path
) -> None:
    conversation = ec.read_conversation(conversation_file, MEMBER)
    assert conversation is not None
    written = ec.export(conversation, MEMBER, tmp_path / "out")

    assert [p.name for p in written] == ["2026-11-09_reglage-de-l-equipe_abcdef12.md"]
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


def test_new_export_replaces_previous_one(
    conversation_file: Path, tmp_path: Path
) -> None:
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
        "2026-11-01_autre_99999999.md",
        "2026-11-09_reglage-de-l-equipe_abcdef12.md",
    ]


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
        "2026-11-12_sans-titre_aaaaaaaa.md",
        "2026-11-12_sans-titre_bbbbbbbb.md",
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
    assert all("_partie-" in p.name for p in written)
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


# Liens signés fictifs : la signature donne un accès temporaire au fichier, elle
# ne doit jamais arriver dans le dépôt.
SIGNED_S3 = (
    "https://bucket-fictif.s3.amazonaws.com/fichier.pdf?X-Amz-Algorithm=AWS4-HMAC"
    "&X-Amz-Credential=FAUSSECLE&X-Amz-Signature=abc123"
)
SIGNED_GOOGLE = "https://storage.googleapis.com/seau/doc.txt?X-Goog-Credential=faux&X-Goog-Signature=def"
SIGNED_AZURE = "https://compte.blob.core.windows.net/c/doc.txt?sv=2024&sig=SIGNATURE"
PLAIN_LINK = "https://docs.djangoproject.com/fr/5.2/?q=signature"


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
    mask_file = Path.home() / ".claude" / ec.MASK_FILE_NAME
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
    links, masked = ec.redact(conversation, words or [])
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
