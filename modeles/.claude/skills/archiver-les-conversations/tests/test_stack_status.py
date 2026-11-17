"""Tests de l'état de la pile avant un envoi (stack_status.py) : un dépôt Git
fictif dont les branches « envoyées » ont leur copie `origin/<branche>`, et
GitHub simulé par le faux `gh` de conftest.py."""

from __future__ import annotations

import stat
from dataclasses import dataclass
from pathlib import Path

import pytest
import stack_status as ss
from conftest import FakeGitHub, commit_file, git, pull

ARCHIVES = Path("docs") / "archives" / "conversations"


@dataclass
class Repo:
    """Dépôt fictif : `main`, puis la pile #58 (a) ← #59 (b) ← #60 (c)."""

    path: Path
    counter: int = 0

    def commit(self, relative: Path | None = None) -> str:
        """Committe un nouveau fichier sur la branche ouverte, rend le commit."""
        self.counter += 1
        relative = relative or Path(f"fichier-{self.counter}.txt")
        return commit_file(self.path, relative, f"contenu {self.counter}\n")

    def branch(self, name: str, start: str, relative: Path | None = None) -> str:
        """Crée `name` depuis `start` avec un commit, rend ce commit."""
        git(self.path, "switch", "--quiet", "-c", name, start)
        return self.commit(relative)

    def push(self, name: str) -> None:
        """Simule l'envoi : la copie `origin/<name>` pointe sur la branche.

        `update-ref` garde la trace des positions successives (reflog), comme
        un vrai `git fetch` : c'est elle qui repère une ancienne version."""
        git(
            self.path,
            "update-ref",
            "-m",
            "envoi simulé",
            f"refs/remotes/origin/{name}",
            f"refs/heads/{name}",
        )

    def head(self, name: str) -> str:
        return git(self.path, "rev-parse", f"refs/heads/{name}")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_git: None) -> Repo:
    """Pile envoyée main ← a (#58) ← b (#59) ← c (#60) ; la branche ouverte
    est `main` et le script tourne depuis le dépôt."""
    path = tmp_path / "Depot"
    path.mkdir()
    git(path, "init", "--quiet", "-b", "main")
    built = Repo(path)
    built.commit()
    built.push("main")
    for name, start in (("a", "main"), ("b", "a"), ("c", "b")):
        built.branch(name, start)
        built.push(name)
    git(path, "switch", "--quiet", "main")
    monkeypatch.chdir(path)
    return built


def stack_pulls(repo: Repo) -> list[dict[str, object]]:
    """Les trois PR de la pile, telles que GitHub les connaît."""
    return [
        pull(58, "a", repo.head("a"), base="main"),
        pull(59, "b", repo.head("b"), base="a"),
        pull(60, "c", repo.head("c"), base="b"),
    ]


def run(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str]:
    """Lance le script, rend son code de sortie et tout ce qu'il a affiché."""
    code = ss.main(list(args))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


# --- Branche nouvelle (pas encore de PR) ---


def test_a_branch_on_the_top_is_accepted(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_OK
    assert "Haut de la pile : PR #60 (c)" in output
    assert "posée sur la PR #60" in output


def test_the_current_branch_is_checked_by_default(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))
    repo.branch("nouvelle", "a")

    code, output = run(capsys)

    assert code == ss.EXIT_RESTACK
    assert "nouvelle" in output


def test_a_branch_below_the_top_is_flagged_with_the_command_to_restack_it(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))
    repo.branch("nouvelle", "a")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_RESTACK
    assert "posée sur la PR #58 (a), pas sur le haut" in output
    assert "git rebase --onto origin/c origin/a nouvelle" in output


@pytest.mark.parametrize("trapped", ["top", "local"])
def test_no_restack_command_is_printed_for_a_branch_name_with_shell_characters(
    repo: Repo,
    fake_gh: FakeGitHub,
    capsys: pytest.CaptureFixture[str],
    trapped: str,
) -> None:
    """La commande de repose est faite pour être lancée (par Claude, après
    accord) : un nom de branche avec `;` ou `$` y ferait exécuter autre chose.
    Git accepte ces caractères dans un nom de branche."""
    pulls = stack_pulls(repo)
    local = "nouvelle"
    if trapped == "top":
        repo.branch("haut;echo$HOME", "c")
        repo.push("haut;echo$HOME")
        pulls.append(pull(61, "haut;echo$HOME", repo.head("haut;echo$HOME"), base="c"))
    else:
        local = "nouvelle;echo$HOME"
    fake_gh.open_pulls(pulls)
    repo.branch(local, "a")

    code, output = run(capsys, "--branch", local)

    assert code == ss.EXIT_RESTACK
    assert "git rebase" not in output
    assert "à la main" in output


def test_a_branch_on_an_old_version_of_the_top_is_flagged(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """La #60 a été reposée et renvoyée après la création de la branche."""
    old_top = repo.head("c")
    repo.branch("nouvelle", "c")
    git(repo.path, "switch", "--quiet", "-C", "c", "b")
    repo.commit()
    repo.push("c")
    fake_gh.open_pulls(stack_pulls(repo))

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_RESTACK
    assert "ancienne version de la PR #60" in output
    assert f"git rebase --onto origin/c {old_top} nouvelle" in output


# --- Branche qui porte déjà une PR ---


def test_the_top_pull_request_itself_is_accepted(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))
    git(repo.path, "switch", "--quiet", "c")
    repo.commit()

    code, output = run(capsys, "--branch", "c")

    assert code == ss.EXIT_OK
    assert "PR #60" in output


def test_a_top_branch_behind_github_is_flagged(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Quelqu'un a poussé sur la #60 : la branche locale n'a pas ce commit."""
    git(repo.path, "switch", "--quiet", "c")
    pushed = repo.commit()
    git(repo.path, "reset", "--quiet", "--hard", "HEAD~1")
    pulls = stack_pulls(repo)
    pulls[2]["headRefOid"] = pushed
    fake_gh.open_pulls(pulls)

    code, output = run(capsys, "--branch", "c")

    assert code == ss.EXIT_RESTACK
    assert "commits de la PR #60 absents" in output


def test_a_pull_request_in_the_middle_points_to_completer_une_pr_empilee(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))

    code, output = run(capsys, "--branch", "b")

    assert code == ss.EXIT_RESTACK
    assert "PR #59, sous la PR #60" in output
    assert "completer-une-pr-empilee" in output


# --- Autres branches locales non envoyées ---


def test_other_unpushed_branches_at_the_same_point_are_named(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))
    repo.branch("concurrente", "c")
    repo.branch("deja-envoyee", "c")
    repo.push("deja-envoyee")
    repo.branch("plus-bas", "a")
    # Sans commit à elle, comme la branche créée d'office pour une copie de
    # travail : rien à ouvrir, donc pas une concurrente.
    git(repo.path, "branch", "vide", "c")
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_OK
    others = [line for line in output.splitlines() if "non envoyées" in line]
    assert len(others) == 1
    assert "(PR #60) : concurrente" in others[0]
    assert "deja-envoyee" not in others[0]
    assert "plus-bas" not in others[0]
    assert "vide" not in others[0]
    assert "nouvelle" not in others[0]


def test_unpushed_branches_sharing_a_wrong_point_are_named_too(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))
    repo.branch("voisine", "a")
    repo.branch("nouvelle", "a")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_RESTACK
    assert "voisine" in output


def test_without_other_unpushed_branch_nothing_is_listed(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))
    repo.branch("nouvelle", "c")

    _, output = run(capsys, "--branch", "nouvelle")

    assert "aucune" in output


# --- Pile vide ou à plusieurs hauts ---


def test_without_open_pull_request_the_top_is_main(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.branch("nouvelle", "main")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_OK
    assert "aucune PR ouverte" in output
    assert "posée sur main" in output


def test_several_tops_are_all_listed(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    repo.branch("independante", "main")
    repo.push("independante")
    pulls = [
        *stack_pulls(repo),
        pull(61, "independante", repo.head("independante"), base="main"),
    ]
    fake_gh.open_pulls(pulls)
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_OK
    assert "PR #60 (c)" in output
    assert "PR #61 (independante)" in output


def test_another_top_with_archives_missing_here_is_flagged(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """L'archive serait refusée après l'ouverture : on le dit avant."""
    repo.branch("independante", "main", ARCHIVES / "conversation.md")
    repo.push("independante")
    pulls = [
        *stack_pulls(repo),
        pull(61, "independante", repo.head("independante"), base="main"),
    ]
    fake_gh.open_pulls(pulls)
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_RESTACK
    assert "#61 (independante)" in output
    assert "archive" in output


# --- Refus ---


def test_github_failure_stops_with_its_own_exit_code(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.fail("authentication required")

    code, output = run(capsys, "--branch", "main")

    assert code == ss.EXIT_ERROR
    assert "gh auth" in output
    # Le script ne fait que lire : la phrase de l'archive n'a pas de sens ici.
    assert "Rien n'a été écrit" not in output


def test_git_failing_midway_stops_instead_of_giving_a_wrong_verdict(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Un commit manque au milieu de l'historique de la branche : Git échoue en
    le parcourant. Le script le dit (code 2) au lieu de conclure sur un
    historique incomplet."""
    fake_gh.open_pulls(stack_pulls(repo))
    missing = repo.branch("nouvelle", "c")
    repo.commit()
    stored = repo.path / ".git" / "objects" / missing[:2] / missing[2:]
    # Git range ses objets en lecture seule : Windows refuse de les supprimer
    # sans ce droit d'écriture.
    stored.chmod(stat.S_IREAD | stat.S_IWRITE)
    stored.unlink()

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_ERROR
    assert "Git" in output


@pytest.mark.parametrize("name", ["inconnue", "--output=fichier", "c..main"])
def test_an_unknown_branch_stops(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    fake_gh.open_pulls(stack_pulls(repo))

    code, output = run(capsys, f"--branch={name}")

    assert code == ss.EXIT_ERROR
    assert "branche locale" in output


def test_a_pull_request_commit_missing_here_asks_for_git_fetch(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls([*stack_pulls(repo), pull(61, "ailleurs", "0" * 40, base="c")])

    code, output = run(capsys, "--branch", "main")

    assert code == ss.EXIT_ERROR
    assert "git fetch" in output


def test_a_detached_head_without_branch_stops(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    git(repo.path, "switch", "--quiet", "--detach", "c")

    code, output = run(capsys)

    assert code == ss.EXIT_ERROR
    assert "--branch" in output
