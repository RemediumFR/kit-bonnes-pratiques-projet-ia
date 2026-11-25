"""Tests de l'état de la pile avant un envoi (stack_status.py) : un dépôt Git
fictif dont les branches « envoyées » ont leur copie `origin/<branche>`, et
GitHub simulé par le faux `gh` de conftest.py."""

from __future__ import annotations

import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import branch_copies
import pytest
import stack_check
import stack_status as ss
from conftest import FakeGitHub, commit_file, git, pull
from stack_check import PARALLEL_LABEL, RESERVED_LABEL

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


# --- Plusieurs hauts : seconde pile voulue ou non ---


def second_pile(repo: Repo, *labels: str, start: str = "main") -> dict[str, object]:
    """Une seconde pile : la PR #61 (independante), posée sur `start`."""
    repo.branch("independante", start)
    repo.push("independante")
    return pull(
        61, "independante", repo.head("independante"), base=start, labels=labels
    )


def test_two_unlabelled_tops_are_listed_and_block_the_push(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Deux membres posés au même endroit sans le savoir (cas constaté dans
    le projet d'origine) : l'envoi attend que ce soit réglé."""
    fake_gh.open_pulls([*stack_pulls(repo), second_pile(repo, start="b")])
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_RESTACK
    assert "PR #60 (c)" in output
    assert "PR #61 (independante)" in output
    assert "l'un des hauts de la pile" in output
    assert "sans l'étiquette pile-parallele : PR #60, PR #61" in output


def test_the_top_pull_request_itself_is_blocked_by_an_unwanted_second_top(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls([*stack_pulls(repo), second_pile(repo)])

    code, output = run(capsys, "--branch", "c")

    assert code == ss.EXIT_RESTACK
    assert "pile-parallele" in output


def test_a_wanted_parallel_pile_is_accepted_on_both_tops(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls([*stack_pulls(repo), second_pile(repo, PARALLEL_LABEL)])
    repo.branch("sur-la-principale", "c")
    repo.branch("sur-la-parallele", "independante")

    main_code, main_output = run(capsys, "--branch", "sur-la-principale")
    parallel_code, parallel_output = run(capsys, "--branch", "sur-la-parallele")

    assert main_code == ss.EXIT_OK
    assert "le haut de la pile." in main_output
    assert "PR #61 (independante) [pile parallèle]" in main_output
    assert parallel_code == ss.EXIT_OK
    assert "pile parallèle voulue" in parallel_output


def test_the_label_on_the_pull_request_opening_the_pile_covers_those_above(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    opening = second_pile(repo, PARALLEL_LABEL)
    repo.branch("dessus", "independante")
    repo.push("dessus")
    above = pull(62, "dessus", repo.head("dessus"), base="independante")
    fake_gh.open_pulls([*stack_pulls(repo), opening, above])
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_OK
    assert "PR #62 (dessus) [pile parallèle]" in output


def test_a_label_on_another_pile_does_not_cover_an_unwanted_fork(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """L'étiquette vaut pour sa pile seulement : une troisième pile, sans
    étiquette, reste une anomalie."""
    labelled = second_pile(repo, PARALLEL_LABEL)
    repo.branch("troisieme", "b")
    repo.push("troisieme")
    fork = pull(62, "troisieme", repo.head("troisieme"), base="b")
    fake_gh.open_pulls([*stack_pulls(repo), labelled, fork])
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_RESTACK
    assert "PR #60, PR #62" in output


def test_restacking_targets_the_main_pile_not_a_parallel_one(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh.open_pulls([*stack_pulls(repo), second_pile(repo, PARALLEL_LABEL)])
    repo.branch("nouvelle", "a")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_RESTACK
    assert "git rebase --onto origin/c origin/a nouvelle" in output


# --- Place réservée dans la pile : étiquette en-preparation, ou brouillon ---


@pytest.mark.parametrize(
    "reservation",
    [{"labels": (RESERVED_LABEL,)}, {"draft": True}],
    ids=["etiquette", "brouillon"],
)
def test_a_reserved_pull_request_is_the_top_and_is_shown_as_such(
    repo: Repo,
    fake_gh: FakeGitHub,
    capsys: pytest.CaptureFixture[str],
    reservation: dict[str, Any],
) -> None:
    """Un membre a réservé sa place (PR #61 en préparation, sur c) : la
    branche suivante se pose dessus, pas à côté."""
    repo.branch("reservee", "c")
    repo.push("reservee")
    reserved = pull(61, "reservee", repo.head("reservee"), base="c", **reservation)
    fake_gh.open_pulls([*stack_pulls(repo), reserved])
    repo.branch("a-cote", "c")
    repo.branch("dessus", "reservee")

    beside_code, beside_output = run(capsys, "--branch", "a-cote")
    above_code, above_output = run(capsys, "--branch", "dessus")

    assert beside_code == ss.EXIT_RESTACK
    assert "Haut de la pile : PR #61 (reservee) [en préparation]" in beside_output
    assert "git rebase --onto origin/reservee origin/c a-cote" in beside_output
    assert above_code == ss.EXIT_OK
    assert "posée sur la PR #61 (reservee), le haut de la pile." in above_output


def archive_tops(repo: Repo, count: int) -> list[dict[str, object]]:
    """La pile, plus `count` PR d'une seconde pile voulue qui portent toutes une
    archive absente de la branche examinée."""
    if "independante" not in git(repo.path, "branch", "--list", "independante"):
        repo.branch("independante", "main", ARCHIVES / "conversation.md")
        repo.push("independante")
    head = repo.head("independante")
    extra = [
        pull(61 + n, f"independante-{n}", head, base="main", labels=(PARALLEL_LABEL,))
        for n in range(count)
    ]
    return [*stack_pulls(repo), *extra]


def test_archives_missing_here_no_longer_block(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Une archive d'une autre PR absente de la
    branche ne bloque plus l'envoi : sa fusion se règle seule (pilote de
    fusion, merge_archives.py). Avant, ce même cas donnait le code 1 et le mot
    « archive » ; la seconde pile est voulue, pour qu'aucune autre règle ne
    refuse."""
    fake_gh.open_pulls(archive_tops(repo, 1))
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_OK
    assert "archive" not in output.lower()


def test_git_calls_do_not_depend_on_the_number_of_pull_requests(
    repo: Repo,
    fake_gh: FakeGitHub,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Le contrôle des archives lançait Git une fois par PR ouverte (environ 75
    appels et de 15 à 21 s avec 70 PR, dans le projet d'origine)."""
    calls: list[list[str]] = []
    original = stack_check.run_command

    def counted(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        if Path(command[0]).stem.lower() == "git":
            calls.append(command)
        return original(command, cwd)

    monkeypatch.setattr(stack_check, "run_command", counted)
    repo.branch("nouvelle", "c")
    counts: list[int] = []
    for extra in (1, 40):
        fake_gh.open_pulls(archive_tops(repo, extra))
        calls.clear()
        code, _ = run(capsys, "--branch", "nouvelle")
        assert code == ss.EXIT_OK
        counts.append(len(calls))

    assert counts[0] == counts[1], counts


# --- Branche envoyée : intégrer, ne pas reposer ---


def test_a_pushed_branch_below_the_top_is_merged_not_rebased(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Une branche déjà sur GitHub ne se réécrit plus : la commande proposée
    est une fusion, que l'envoi normal accepte."""
    fake_gh.open_pulls(stack_pulls(repo))
    repo.branch("envoyee", "a")
    repo.push("envoyee")

    code, output = run(capsys, "--branch", "envoyee")

    assert code == ss.EXIT_RESTACK
    assert "posée sur la PR #58 (a), pas sur le haut" in output
    assert "git switch envoyee" in output
    assert "git merge --no-edit origin/c" in output
    assert "git rebase" not in output


def test_a_branch_behind_its_github_copy_is_fast_forwarded(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Un autre poste a envoyé un commit sur la #60 (par exemple la fusion de
    la PR du dessous) : la branche locale n'a rien de plus."""
    git(repo.path, "switch", "--quiet", "c")
    repo.commit()
    repo.push("c")
    git(repo.path, "reset", "--quiet", "--hard", "HEAD~1")
    fake_gh.open_pulls(stack_pulls(repo))

    code, output = run(capsys, "--branch", "c")

    assert code == ss.EXIT_RESTACK
    assert "en retard sur sa copie GitHub" in output
    assert "git merge --ff-only origin/c" in output


def test_a_branch_with_commits_on_both_sides_is_merged_with_its_copy(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Scénario constaté dans le projet d'origine, rendu sûr : un membre
    intègre la PR du dessous dans la #60 pendant que l'autre a un commit non
    envoyé sur la #60."""
    git(repo.path, "switch", "--quiet", "c")
    shared = repo.head("c")
    repo.commit()
    repo.push("c")  # envoi de l'autre poste
    git(repo.path, "reset", "--quiet", "--hard", shared)
    repo.commit()  # travail local pas encore envoyé
    fake_gh.open_pulls(stack_pulls(repo))

    code, output = run(capsys, "--branch", "c")

    assert code == ss.EXIT_RESTACK
    assert "pas encore envoyés" in output
    assert "git merge --no-edit origin/c" in output
    assert "git rebase" not in output


def test_a_rewritten_copy_replays_only_the_local_unpushed_commits(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exception à la règle : la #60 a été reposée et renvoyée en force par un
    autre poste. `git pull` créerait des doublons ; la commande ne rejoue que
    le commit local, depuis l'ancienne position notée par `git fetch`."""
    git(repo.path, "switch", "--quiet", "c")
    old_copy = repo.head("c")
    repo.commit()  # travail local pas encore envoyé
    git(repo.path, "switch", "--quiet", "-c", "reecrite", "b")
    rewritten = repo.commit()
    git(
        repo.path, "update-ref", "-m", "envoi forcé", "refs/remotes/origin/c", rewritten
    )
    fake_gh.open_pulls(stack_pulls(repo))

    code, output = run(capsys, "--branch", "c")

    assert code == ss.EXIT_RESTACK
    assert "a été réécrite" in output
    assert "Jamais `git pull`" in output
    assert f"git rebase --onto origin/c {old_copy} c" in output


def test_a_rewritten_copy_without_its_old_position_asks_for_a_manual_check(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Sans trace de l'ancienne position (reflog vidé), aucune commande n'est
    devinée."""
    git(repo.path, "switch", "--quiet", "c")
    repo.commit()
    git(repo.path, "switch", "--quiet", "-c", "reecrite", "b")
    rewritten = repo.commit()
    git(repo.path, "update-ref", "refs/remotes/origin/c", rewritten)
    git(repo.path, "reflog", "expire", "--expire=all", "refs/remotes/origin/c")
    fake_gh.open_pulls(stack_pulls(repo))

    code, output = run(capsys, "--branch", "c")

    assert code == ss.EXIT_RESTACK
    assert "Ancienne position introuvable" in output
    assert "git rebase" not in output


def squash_into_main(repo: Repo, branch: str, extra: bool = False) -> None:
    """Simule un « Squash and merge » de `branch` dans `main` sur GitHub ;
    `extra` ajoute ensuite à `main` un contenu venu d'ailleurs."""
    git(repo.path, "switch", "--quiet", "main")
    git(repo.path, "merge", "--quiet", "--squash", branch)
    git(repo.path, "commit", "--quiet", "-m", f"{branch} (squash)")
    if extra:
        repo.commit()
    repo.push("main")


def test_after_a_squash_the_next_pull_request_merges_main_keeping_its_content(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """La #58 (a) est fusionnée : `main` a exactement son contenu, que la #59
    contient déjà. La fusion `-s ours` est exacte et évite le conflit."""
    squash_into_main(repo, "a")
    fake_gh.open_pulls(
        [
            pull(59, "b", repo.head("b"), base="main"),
            pull(60, "c", repo.head("c"), base="b"),
        ]
    )

    code, output = run(capsys, "--branch", "b")

    assert code == ss.EXIT_RESTACK
    assert f"commit {repo.head('a')[:7]}" in output
    assert "git merge -s ours --no-edit origin/main" in output


def test_after_a_squash_with_other_content_in_main_the_merge_is_a_normal_one(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """`main` a reçu autre chose que la #58 : `-s ours` perdrait ce contenu."""
    squash_into_main(repo, "a", extra=True)
    fake_gh.open_pulls(
        [
            pull(59, "b", repo.head("b"), base="main"),
            pull(60, "c", repo.head("c"), base="b"),
        ]
    )

    code, output = run(capsys, "--branch", "b")

    assert code == ss.EXIT_RESTACK
    assert "git merge --no-edit origin/main" in output
    assert "-s ours" not in output


# --- Autres branches de PR à récupérer (--other-branches) ---


def pulls_from_github(repo: Repo) -> list[dict[str, object]]:
    """Les trois PR de la pile, au dernier commit de leur copie GitHub (celui
    que GitHub connaît, envoyé depuis un autre poste)."""
    return [
        pull(
            number,
            name,
            git(repo.path, "rev-parse", f"refs/remotes/origin/{name}"),
            base=base,
        )
        for number, name, base in ((58, "a", "main"), (59, "b", "a"), (60, "c", "b"))
    ]


def sent_from_elsewhere(repo: Repo, name: str) -> None:
    """Un autre poste envoie un commit sur `name` : la copie GitHub avance, la
    branche locale reste où elle était."""
    git(repo.path, "switch", "--quiet", name)
    repo.commit()
    repo.push(name)
    git(repo.path, "reset", "--quiet", "--hard", "HEAD~1")
    git(repo.path, "switch", "--quiet", "main")


def both_sides(repo: Repo, name: str) -> None:
    """Un autre poste envoie un commit sur `name`, pendant qu'un commit local
    n'est pas encore envoyé."""
    git(repo.path, "switch", "--quiet", name)
    shared = repo.head(name)
    repo.commit()
    repo.push(name)
    git(repo.path, "reset", "--quiet", "--hard", shared)
    repo.commit()
    git(repo.path, "switch", "--quiet", "main")


def section(output: str) -> list[str]:
    """Les lignes de la section des autres branches (vide sans elle)."""
    lines = output.splitlines()
    header = branch_copies.OTHER_BRANCHES_HEADER
    starts = [i for i, line in enumerate(lines) if line.startswith(header)]
    return lines[starts[0] :] if starts else []


def test_other_branches_to_retrieve_are_listed_with_their_command(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Un membre a envoyé un commit sur la #58 et sur la #59, où un autre a aussi un
    commit non envoyé : la plus simple d'abord, chacune avec sa commande. La
    branche examinée reste bien placée : le code de sortie ne change pas."""
    both_sides(repo, "a")
    sent_from_elsewhere(repo, "b")
    fake_gh.open_pulls(pulls_from_github(repo))
    repo.branch("nouvelle", "c")

    code, output = run(capsys, "--branch", "nouvelle", "--other-branches")
    _, without = run(capsys, "--branch", "nouvelle")

    assert code == ss.EXIT_OK
    assert section(output) == [
        section(output)[0],
        "- b (en retard) : git switch b, puis git merge --ff-only origin/b",
        (
            "- a (commits des deux côtés) : git switch a, puis git merge "
            "--no-edit origin/a, puis relancer les tests"
        ),
    ]
    assert "git worktree list" in section(output)[0]
    assert section(without) == []


@pytest.mark.parametrize("reflog", ["garde", "vide"])
def test_another_branch_with_a_rewritten_copy_replays_only_its_own_commits(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str], reflog: str
) -> None:
    """La #60 a été reposée et renvoyée en force ailleurs : jamais `git pull`.
    Sans trace de l'ancienne position, aucune commande n'est devinée."""
    git(repo.path, "switch", "--quiet", "c")
    old_copy = repo.head("c")
    repo.commit()  # travail local pas encore envoyé
    git(repo.path, "switch", "--quiet", "-c", "reecrite", "b")
    rewritten = repo.commit()
    git(
        repo.path, "update-ref", "-m", "envoi forcé", "refs/remotes/origin/c", rewritten
    )
    if reflog == "vide":
        git(repo.path, "reflog", "expire", "--expire=all", "refs/remotes/origin/c")
    fake_gh.open_pulls(pulls_from_github(repo))

    _, output = run(capsys, "--branch", "main", "--other-branches")

    assert len(section(output)) == 2
    if reflog == "garde":
        assert section(output)[1] == (
            "- c (copie GitHub réécrite, jamais git pull) : "
            f"git rebase --onto origin/c {old_copy} c"
        )
    else:
        assert "ancienne position introuvable" in section(output)[1]
        assert "git rebase" not in section(output)[1]


def test_nothing_is_listed_when_no_other_branch_is_to_retrieve(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Rien à récupérer : une branche avec seulement du travail non envoyé, une
    branche sans PR, et la branche examinée elle-même, déjà dite par son
    verdict."""
    git(repo.path, "switch", "--quiet", "a")
    repo.commit()  # non envoyé : rien à récupérer
    repo.branch("sans-pr", "main")
    repo.push("sans-pr")
    sent_from_elsewhere(repo, "sans-pr")
    sent_from_elsewhere(repo, "b")
    fake_gh.open_pulls(pulls_from_github(repo))

    code, output = run(capsys, "--branch", "b", "--other-branches")

    assert code == ss.EXIT_RESTACK
    assert "en retard sur sa copie GitHub" in output
    assert section(output) == []


def test_the_list_is_cut_after_the_limit_simplest_first(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    """Au-delà de la limite, le nombre restant et la commande de la liste
    complète. Les branches en retard passent avant, même plus loin par leur
    nom."""
    both_sides(repo, "a")
    sent_from_elsewhere(repo, "b")
    sent_from_elsewhere(repo, "c")
    fake_gh.open_pulls(pulls_from_github(repo))

    _, cut = run(capsys, "--branch", "main", "--other-branches", "--limit", "2")
    _, full = run(capsys, "--branch", "main", "--other-branches", "--limit", "0")

    assert [line.split(" ")[1] for line in section(cut)[1:3]] == ["b", "c"]
    assert section(cut)[3] == (
        "- et 1 autres : python .claude/skills/archiver-les-conversations/"
        "stack_status.py --other-branches --limit 0"
    )
    assert len(section(full)) == 4
    assert "- a (commits des deux côtés)" in section(full)[3]


def test_no_command_is_printed_for_another_branch_with_shell_characters(
    repo: Repo, fake_gh: FakeGitHub, capsys: pytest.CaptureFixture[str]
) -> None:
    trapped = "piege;echo$HOME"
    repo.branch(trapped, "c")
    repo.push(trapped)
    sent_from_elsewhere(repo, trapped)
    remote = git(repo.path, "rev-parse", f"refs/remotes/origin/{trapped}")
    fake_gh.open_pulls([*pulls_from_github(repo), pull(61, trapped, remote, base="c")])

    _, output = run(capsys, "--branch", "main", "--other-branches")

    assert len(section(output)) == 2
    assert "à la main" in section(output)[1]
    assert "git merge" not in section(output)[1]


def test_git_calls_do_not_grow_with_the_number_of_branches(
    repo: Repo,
    fake_gh: FakeGitHub,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Chaque appel à Git coûte environ 0,17 s sous Windows : le contrôle lancé
    au démarrage lit l'historique de toutes les branches d'un coup (16,5 s
    branche par branche, avec 96 branches, dans le projet d'origine)."""
    calls: list[list[str]] = []
    original = stack_check.run_command

    def counting(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return original(command, cwd)

    monkeypatch.setattr(stack_check, "run_command", counting)
    fake_gh.open_pulls(stack_pulls(repo))
    repo.branch("nouvelle", "c")

    def git_calls() -> int:
        calls.clear()
        run(capsys, "--branch", "nouvelle", "--other-branches")
        return sum(1 for command in calls if Path(command[0]).stem.lower() == "git")

    few = git_calls()
    for index in range(6):
        repo.branch(f"autre-{index}", "a")
    assert git_calls() == few


def test_a_branch_name_with_a_line_separator_does_not_hide_another_copy(
    repo: Repo,
) -> None:
    """Git accepte le séparateur de ligne Unicode (U+2028) dans un nom de
    branche, et `str.splitlines()` coupe dessus : une copie GitHub nommée
    `main<U+2028>x` prenait la place de celle de `main` (relevé par une revue
    de sécurité). Seul le retour à la ligne sépare les lignes de Git."""
    git(repo.path, "switch", "--quiet", "-c", "piege", "main")
    trap = repo.commit()
    git(repo.path, "update-ref", "refs/remotes/origin/main x", trap)

    local, copies = ss.LocalRepository(repo.path).branch_tips()

    assert copies["main"] == repo.head("main")
    assert copies["main x"] == trap
    assert local["main"] == repo.head("main")


def test_the_commit_graph_holds_the_same_history_as_git(repo: Repo) -> None:
    """L'historique lu en un appel donne, pour chaque branche, exactement les
    commits que rend `git rev-list`, fusions comprises."""
    git(repo.path, "switch", "--quiet", "-c", "fusion", "a")
    repo.commit()
    git(repo.path, "merge", "--quiet", "--no-edit", "--no-ff", "c")
    graph = branch_copies.CommitGraph.read(stack_check.Repository(repo.path))

    for name in ("main", "a", "b", "c", "fusion"):
        expected = set(git(repo.path, "rev-list", f"refs/heads/{name}").splitlines())
        assert graph.ancestors(repo.head(name)) == expected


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
