"""Tests du contrôle « archives présentes ailleurs » (stack_check.py), et de son
effet sur l'export et le comptage : un dépôt Git fictif, GitHub simulé par le
faux `gh` de conftest.py."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import count_tokens as ct
import export_conversations as ec
import pytest
import stack_check as sc
from conftest import FakeGitHub, commit_file, git, pull

ARCHIVES = Path("docs") / "archives" / "conversations"
TOKENS = Path("docs") / "consommation-ia"


@dataclass
class Stack:
    """Dépôt fictif : la branche ouverte `base`, et les derniers commits de
    branches qui ont chacune une PR ouverte."""

    repo: Path
    heads: dict[str, str]


@pytest.fixture
def stack(tmp_path: Path, isolated_git: None) -> Stack:
    """`base` a une archive ; au-dessus, trois branches : une nouvelle archive,
    un nouveau comptage, du code seulement. La branche ouverte reste `base`."""
    repo = tmp_path / "Depot"
    repo.mkdir()
    git(repo, "init", "--quiet", "-b", "base")
    commit_file(repo, ARCHIVES / "ancienne.md", "Ancienne conversation.\n")
    heads: dict[str, str] = {}
    for branch, relative in (
        ("archive-plus-haut", ARCHIVES / "nouvelle.md"),
        ("jetons-plus-haut", TOKENS / "camille.csv"),
        ("code-seulement", Path("backend") / "module.py"),
    ):
        git(repo, "switch", "--quiet", "-c", branch, "base")
        heads[branch] = commit_file(repo, relative, f"{branch}\n")
    git(repo, "switch", "--quiet", "base")
    return Stack(repo, heads)


# --- Le contrôle ---


def test_without_open_pull_request_writing_is_allowed_even_outside_git(
    tmp_path: Path,
) -> None:
    sc.check_archive_target(tmp_path / "pas-un-depot")


def test_a_pull_request_with_code_only_does_not_block(
    stack: Stack, fake_gh: FakeGitHub
) -> None:
    fake_gh.open_pulls([pull(36, "code-seulement", stack.heads["code-seulement"])])

    sc.check_archive_target(stack.repo / ARCHIVES)


@pytest.mark.parametrize("branch", ["archive-plus-haut", "jetons-plus-haut"])
def test_archives_or_counts_missing_from_this_branch_block_and_are_named(
    stack: Stack, fake_gh: FakeGitHub, branch: str
) -> None:
    fake_gh.open_pulls(
        [
            pull(35, "code-seulement", stack.heads["code-seulement"]),
            pull(36, branch, stack.heads[branch]),
        ]
    )

    with pytest.raises(sc.StackCheckError) as refused:
        sc.check_archive_target(stack.repo / ARCHIVES)

    message = str(refused.value)
    assert f"#36 ({branch})" in message
    assert "#35" not in message


def test_archives_already_in_this_branch_do_not_block(
    stack: Stack, fake_gh: FakeGitHub
) -> None:
    """Une PR plus basse dans la pile : ses archives sont déjà ici."""
    git(stack.repo, "switch", "--quiet", "archive-plus-haut")
    fake_gh.open_pulls([pull(34, "base", git(stack.repo, "rev-parse", "base"))])

    sc.check_archive_target(stack.repo / ARCHIVES)


def test_a_commit_missing_from_this_computer_asks_for_git_fetch(
    stack: Stack, fake_gh: FakeGitHub
) -> None:
    fake_gh.open_pulls([pull(36, "ailleurs", "0" * 40)])

    with pytest.raises(sc.StackCheckError, match="git fetch"):
        sc.check_archive_target(stack.repo / ARCHIVES)


def test_github_failure_refuses_and_says_what_to_do(
    stack: Stack, fake_gh: FakeGitHub
) -> None:
    fake_gh.fail("authentication required")

    with pytest.raises(sc.StackCheckError) as refused:
        sc.check_archive_target(stack.repo / ARCHIVES)

    assert "gh auth" in str(refused.value)
    assert "authentication required" in str(refused.value)
    assert str(refused.value).endswith("Rien n'a été écrit.")


def test_missing_gh_refuses_and_says_what_to_do(
    stack: Stack, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = tmp_path / "aucun-programme"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))

    with pytest.raises(sc.StackCheckError, match="gh auth login"):
        sc.check_archive_target(stack.repo / ARCHIVES)


@pytest.mark.parametrize(
    "reply",
    [
        "pas du JSON",
        json.dumps([{"number": 36}]),
        # Un « commit » qui serait pris pour une option ou une plage par Git.
        json.dumps([pull(36, "x", "--output=/tmp/fichier")]),
    ],
)
def test_unreadable_github_reply_refuses(
    stack: Stack, fake_gh: FakeGitHub, reply: str
) -> None:
    fake_gh.open_pulls([])
    fake_gh.reply_file.write_text(reply, encoding="utf-8")

    with pytest.raises(sc.StackCheckError, match="illisible"):
        sc.check_archive_target(stack.repo / ARCHIVES)


def test_open_pull_requests_outside_git_refuse(
    tmp_path: Path, fake_gh: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    fake_gh.open_pulls([pull(36, "ailleurs", "a" * 40)])

    with pytest.raises(sc.StackCheckError, match="dépôt Git"):
        sc.check_archive_target(tmp_path / "pas-un-depot")


# --- Effet sur l'export et le comptage ---


def write_conversation(folder: Path) -> None:
    """Une conversation fictive avec une réponse comptable."""
    folder.mkdir(parents=True, exist_ok=True)
    entries = [
        {
            "type": "user",
            "timestamp": "2026-11-09T10:00:00.000Z",
            "message": {"content": "Bonjour"},
        },
        {
            "type": "assistant",
            "timestamp": "2026-11-09T10:01:00.000Z",
            "requestId": "req-1",
            "message": {
                "id": "msg-1",
                "model": "modele-a",
                "content": [{"type": "text", "text": "Bonjour."}],
                "usage": {"input_tokens": 10, "output_tokens": 5},
            },
        },
    ]
    (folder / "cafe0123-0000-4000-8000-000000000000.jsonl").write_text(
        "\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8"
    )


def test_export_refused_writes_nothing(
    stack: Stack, fake_gh: FakeGitHub, tmp_path: Path
) -> None:
    sources = tmp_path / "conversations"
    write_conversation(sources)
    fake_gh.open_pulls(
        [pull(36, "archive-plus-haut", stack.heads["archive-plus-haut"])]
    )
    before = sorted(p.name for p in (stack.repo / ARCHIVES).iterdir())

    code = ec.main(
        [
            "--member",
            "Camille",
            "--dest",
            str(stack.repo / ARCHIVES),
            "--source",
            str(sources),
        ]
    )

    assert code == 1
    assert sorted(p.name for p in (stack.repo / ARCHIVES).iterdir()) == before


def test_count_refused_writes_nothing(
    stack: Stack, fake_gh: FakeGitHub, tmp_path: Path
) -> None:
    sources = tmp_path / "conversations"
    write_conversation(sources)
    docs = stack.repo / TOKENS
    docs.mkdir(parents=True)
    (docs / "tarifs.csv").write_text(
        "modele,vitesse,palier_au_dela_de,valable_depuis,prix_entree,"
        "prix_ecriture_cache_5min,prix_ecriture_cache_1h,prix_lecture_cache,"
        "prix_sortie,releve_le,source\n"
        "modele-a,standard,0,,4,5,8,0.20,20,2026-11-01,https://exemple.test\n",
        encoding="utf-8",
    )
    fake_gh.open_pulls([pull(36, "jetons-plus-haut", stack.heads["jetons-plus-haut"])])

    code = ct.main(
        ["--member", "Camille", "--dir", str(docs), "--source", str(sources)]
    )

    assert code == 1
    assert not (docs / "camille.csv").exists()


def test_export_and_count_are_allowed_when_nothing_is_missing(
    stack: Stack, fake_gh: FakeGitHub, tmp_path: Path
) -> None:
    sources = tmp_path / "conversations"
    write_conversation(sources)
    fake_gh.open_pulls([pull(36, "code-seulement", stack.heads["code-seulement"])])

    code = ec.main(
        [
            "--member",
            "Camille",
            "--dest",
            str(stack.repo / ARCHIVES),
            "--source",
            str(sources),
        ]
    )

    assert code == 0
    assert any("cafe0123" in p.name for p in (stack.repo / ARCHIVES).iterdir())
