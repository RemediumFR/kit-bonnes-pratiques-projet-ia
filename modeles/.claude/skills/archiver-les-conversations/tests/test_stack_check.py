"""Tests de la lecture des PR ouvertes et du dépôt (stack_check.py), que
stack_status.py, branch_copies.py et usage_report.py réutilisent : un dépôt Git
fictif, GitHub simulé par le faux `gh` de conftest.py.

Le contrôle avant d'écrire des archives ou des comptages, longtemps ici, est
passé à côté du pilote de fusion (merge_archives.check_archive_target, relecture
structurelle) : ses tests sont dans test_merge_archives.py. Les tests de l'ancien
contrôle (archives absentes, recopiées par une reposition, ligne de Git
illisible) sont partis avec lui."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import stack_check as sc
from conftest import FakeGitHub, commit_file, git, pull


@pytest.fixture
def repo(tmp_path: Path, isolated_git: None) -> Path:
    """Dépôt fictif d'un seul commit."""
    repo = tmp_path / "Depot"
    repo.mkdir()
    git(repo, "init", "--quiet", "-b", "base")
    commit_file(repo, Path("LISEZMOI.md"), "Dépôt fictif.\n")
    return repo


def test_a_commit_missing_from_this_computer_asks_for_git_fetch(
    repo: Path, fake_gh: FakeGitHub
) -> None:
    fake_gh.open_pulls([pull(36, "ailleurs", "0" * 40)])
    pulls = sc.open_pull_requests(repo)

    with pytest.raises(sc.StackCheckError, match="git fetch"):
        sc.check_commits_present(sc.Repository(repo), pulls)


def test_github_failure_refuses_and_says_what_to_do(
    repo: Path, fake_gh: FakeGitHub
) -> None:
    fake_gh.fail("authentication required")

    with pytest.raises(sc.StackCheckError) as refused:
        sc.open_pull_requests(repo)

    assert "gh auth" in str(refused.value)
    assert "authentication required" in str(refused.value)


def test_missing_gh_refuses_and_says_what_to_do(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = tmp_path / "aucun-programme"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))

    with pytest.raises(sc.StackCheckError, match="gh auth login"):
        sc.open_pull_requests(repo)


@pytest.mark.parametrize(
    "reply",
    [
        "pas du JSON",
        json.dumps([{"number": 36}]),
        # Un « commit » qui serait pris pour une option ou une plage par Git.
        json.dumps([pull(36, "x", "--output=/tmp/fichier")]),
        # Brouillon et étiquettes : absents, ou d'un autre type que prévu.
        json.dumps([{**pull(36, "x", "a" * 40), "isDraft": "false"}]),
        json.dumps([{**pull(36, "x", "a" * 40), "isDraft": 0}]),
        json.dumps(
            [{k: v for k, v in pull(36, "x", "a" * 40).items() if k != "labels"}]
        ),
        json.dumps([{**pull(36, "x", "a" * 40), "labels": ["pile-parallele"]}]),
        json.dumps([{**pull(36, "x", "a" * 40), "labels": [{"name": ""}]}]),
    ],
)
def test_unreadable_github_reply_refuses(
    repo: Path, fake_gh: FakeGitHub, reply: str
) -> None:
    fake_gh.open_pulls([])
    fake_gh.reply_file.write_text(reply, encoding="utf-8")

    with pytest.raises(sc.StackCheckError, match="illisible"):
        sc.open_pull_requests(repo)


def test_reservation_and_parallel_label_are_read(
    repo: Path, fake_gh: FakeGitHub
) -> None:
    fake_gh.open_pulls(
        [
            pull(35, "rien", "c" * 40, labels=("autre",)),
            pull(36, "brouillon", "a" * 40, draft=True),
            pull(37, "reservee", "d" * 40, labels=(sc.RESERVED_LABEL,)),
            pull(38, "parallele", "b" * 40, labels=("autre", sc.PARALLEL_LABEL)),
        ]
    )

    pulls = sc.open_pull_requests(repo)

    assert [(p.number, p.reserved, p.parallel) for p in pulls] == [
        (35, False, False),
        (36, True, False),
        (37, True, False),
        (38, False, True),
    ]


def test_a_folder_outside_git_is_not_a_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))

    with pytest.raises(sc.StackCheckError, match="dépôt Git"):
        sc.Repository(tmp_path / "pas-un-depot")
