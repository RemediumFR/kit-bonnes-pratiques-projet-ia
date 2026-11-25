"""Tests de la suite de l'ouverture d'une PR : rappel (pr_followup_guard.py) et
refus du second envoi (push_guard.py, avec pr_followup.py).

De vrais dépôts Git temporaires ; seule la lecture de la PR sur GitHub
(`pr_followup.pr_view`) est remplacée, par une PR décrite dans le test.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pr_followup
import pr_followup_guard as fg
import pytest
from guard_helpers import SESSION, SETTINGS, Workspace, git

BRANCH = "feat/suite"
NUMBER = 42
CREATE = f"gh pr create --head {BRANCH} --base feat/base --title titre --body-file d.md"
RESERVE = (
    f"gh pr create --head {BRANCH} --base feat/base --label en-preparation "
    '--title "[WIP] titre" --body-file d.md'
)
PUSH = f"git push origin {BRANCH}"
URL = f"https://github.com/exemple/depot/pull/{NUMBER}\n"


class FakeGitHub:
    """La PR telle que GitHub la décrirait : étiquettes et description."""

    def __init__(self) -> None:
        self.labels: list[str] = []
        self.body = ""
        self.calls = 0
        self.answers = True

    def view(self, directory: Path, number: int) -> dict[str, Any] | None:
        self.calls += 1
        if not self.answers:
            return None
        return {"labels": [{"name": name} for name in self.labels], "body": self.body}


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    fake = FakeGitHub()
    monkeypatch.setattr(pr_followup, "pr_view", fake.view)
    return fake


@pytest.fixture
def repo(workspace: Workspace) -> Workspace:
    """Le dépôt fictif, sur la branche de la PR, avec un commit de travail."""
    git(workspace.repo, "switch", "--quiet", "-c", BRANCH)
    commit(workspace, "backend/code.py", "code\n", "feat: le travail")
    return workspace


def skill_text(name: str) -> str:
    """Texte d'un skill du dépôt (.claude/skills/<nom>/SKILL.md)."""
    return (SETTINGS.parent / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


def commit(workspace: Workspace, name: str, text: str, message: str) -> None:
    path = workspace.repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    # Le message s'ajoute au texte : deux commits du même fichier diffèrent.
    path.write_text(f"{text}{message}\n", encoding="utf-8")
    git(workspace.repo, "add", name)
    git(workspace.repo, "commit", "--quiet", "-m", message)


def post(
    workspace: Workspace,
    tool: str,
    tool_input: dict[str, Any],
    stdout: str = "",
    call_id: str | None = None,
) -> str | None:
    """Le hook PostToolUse après un outil : le message pour Claude, ou None."""
    payload: dict[str, Any] = {
        "session_id": SESSION,
        "hook_event_name": "PostToolUse",
        "cwd": str(workspace.repo),
        "tool_name": tool,
        "tool_input": tool_input,
        "tool_response": {"stdout": stdout, "stderr": "", "interrupted": False},
    }
    if call_id is not None:
        payload["tool_use_id"] = call_id
    out = io.StringIO()
    fg.run(io.StringIO(json.dumps(payload)), out, workspace.followups)
    if not out.getvalue():
        return None
    output = json.loads(out.getvalue())
    assert output["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
    return str(output["hookSpecificOutput"]["additionalContext"])


def shell(
    workspace: Workspace, command: str, stdout: str = "", tool: str = "Bash"
) -> str | None:
    return post(workspace, tool, {"command": command}, stdout)


def rename(workspace: Workspace, title: str, session: str = "self") -> None:
    post(
        workspace,
        "mcp__ccd_session_mgmt__set_session_title",
        {"session_id": session, "title": title},
    )


def do_whole_followup(workspace: Workspace) -> None:
    rename(workspace, f"PR #{NUMBER} : suite de l'ouverture")
    commit(workspace, "docs/archives/conversations/c.md", "x\n", "docs: archive")
    commit(workspace, "docs/consommation-ia/t.csv", "x\n", "docs: jetons")
    commit(
        workspace,
        "docs/bienvenue.md",
        f"- Suite des PR ([#{NUMBER}](lien))\n",
        f"docs: ajoute la PR #{NUMBER} à bienvenue.md",
    )


# --- Rappel après l'ouverture --------------------------------------------------------


def test_opening_reminds_the_four_steps_with_the_pr_number(repo: Workspace) -> None:
    shown = shell(repo, CREATE, URL)
    assert shown is not None
    assert f"PR #{NUMBER} ouverte" in shown
    assert f"« PR #{NUMBER} : sujet »" in shown
    for step in ("archive des conversations", "jetons", "docs/bienvenue.md"):
        assert step in shown
    assert f"#{NUMBER}, commit à part" in shown


def test_a_second_launch_of_the_same_call_stays_silent(repo: Workspace) -> None:
    """Deux filtres `if` (`*pr create*`, `*pr edit*`) peuvent viser une même
    commande : Claude Code lance alors le hook deux fois, avec la même entrée.
    Le second lancement ne rappelle ni n'écrit rien (journal des
    problèmes)."""
    command = CREATE
    first = post(repo, "Bash", {"command": command}, URL, call_id="toolu_01Double")
    assert first is not None and f"PR #{NUMBER} ouverte" in first
    written = repo.followups.stat().st_mtime_ns
    second = post(repo, "Bash", {"command": command}, URL, call_id="toolu_01Double")
    assert second is None
    assert repo.followups.stat().st_mtime_ns == written


def test_opening_from_powershell_is_followed_too(repo: Workspace) -> None:
    shown = shell(repo, CREATE, URL, tool="PowerShell")
    assert shown is not None and f"PR #{NUMBER} ouverte" in shown


def test_dry_run_and_other_commands_start_nothing(repo: Workspace) -> None:
    assert shell(repo, CREATE + " --dry-run", URL) is None
    assert shell(repo, "gh pr view 42", URL) is None
    assert repo.command(PUSH) == (None, "")


def test_unreadable_number_warns_instead_of_staying_silent(repo: Workspace) -> None:
    shown = shell(repo, CREATE, "rien d'utile\n")
    assert shown is not None and "à la main" in shown


# --- Refus du second envoi -----------------------------------------------------------


def test_second_push_is_refused_until_every_step_is_done(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, CREATE, URL)
    decision, reason = repo.command(PUSH)
    assert decision == "deny"
    for step in pr_followup.Step:
        assert step.value in reason
    do_whole_followup(repo)
    assert repo.command(PUSH) == (None, "")


def test_each_missing_step_alone_still_refuses(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, CREATE, URL)
    do_whole_followup(repo)
    git(repo.repo, "reset", "--quiet", "--hard", "HEAD~1")  # sans bienvenue.md
    decision, reason = repo.command(PUSH)
    assert decision == "deny"
    assert reason.count("Manque : ligne de la PR dans docs/bienvenue.md.") == 1


def test_welcome_line_must_cite_this_pr(repo: Workspace, github: FakeGitHub) -> None:
    shell(repo, CREATE, URL)
    rename(repo, f"PR #{NUMBER} : sujet")
    commit(repo, "docs/archives/conversations/c.md", "x\n", "archive")
    commit(repo, "docs/consommation-ia/t.csv", "x\n", "jetons")
    commit(repo, "docs/bienvenue.md", f"- autre PR (#{NUMBER}1)\n", "bienvenue")
    decision, reason = repo.command(PUSH)
    assert decision == "deny" and "bienvenue" in reason


def test_steps_done_before_the_opening_do_not_count(
    repo: Workspace, github: FakeGitHub
) -> None:
    commit(repo, "docs/archives/conversations/c.md", "x\n", "archive trop tôt")
    shell(repo, CREATE, URL)
    decision, reason = repo.command(PUSH)
    assert decision == "deny" and "archive des conversations" in reason


def test_rename_must_be_this_conversation_and_name_the_pr(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, CREATE, URL)
    do_whole_followup(repo)
    path = repo.followups
    state = json.loads(path.read_text(encoding="utf-8"))
    state["followups"][BRANCH]["renamed"] = False
    path.write_text(json.dumps(state), encoding="utf-8")
    rename(repo, f"PR #{NUMBER} : sujet", session="local_autre")
    rename(repo, "suite de l'ouverture")
    rename(repo, f"PR #{NUMBER}1 : autre")
    decision, reason = repo.command(PUSH)
    assert decision == "deny" and "renommage" in reason
    rename(repo, f"PR #19, #{NUMBER} : deux sujets")
    assert repo.command(PUSH) == (None, "")


def test_a_step_deferred_in_the_description_lets_the_push_through(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, CREATE, URL)
    rename(repo, f"PR #{NUMBER} : sujet")
    commit(repo, "docs/bienvenue.md", f"- PR #{NUMBER}\n", "bienvenue")
    github.body = (
        "## Suite\n"
        "- [ ] Reporté — archive : refusée par stack_check.py\n"
        "- [x] Sans objet – jetons : compte fait dans la PR #41\n"
    )
    assert repo.command(PUSH) == (None, "")


@pytest.mark.parametrize(
    "box",
    [
        "- [ ] Archive : en attente de l'ouverture",  # mots libres, sans marqueur
        "- [ ] Archive et jetons : plus tard",
        "- [x] Reporté — archive : faite depuis",  # report coché : étape faite
        "- [ ] Reporté — archive",  # report sans raison
        "- [ ] Reporté — archive :   ",
        "Reporté — archive : hors d'une case",
    ],
)
def test_only_the_fixed_marker_defers_a_step(box: str) -> None:
    assert pr_followup.Step.ARCHIVE not in pr_followup.deferred_steps(box)


def test_examples_of_the_skill_are_deferrals() -> None:
    """Les deux exemples du skill preparer-la-pr (section 6) valent report."""
    text = skill_text("preparer-la-pr")
    assert pr_followup.deferred_steps(text) == {
        pr_followup.Step.ARCHIVE,
        pr_followup.Step.TOKENS,
    }


def test_reservation_boxes_are_not_a_deferral(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, CREATE, URL)
    rename(repo, f"PR #{NUMBER} : sujet")
    commit(repo, "docs/bienvenue.md", f"- PR #{NUMBER}\n", "bienvenue")
    github.body = reservation_description()
    decision, reason = repo.command(PUSH)
    assert decision == "deny"
    assert "archive des conversations" in reason and "jetons" in reason


def reservation_description() -> str:
    """La description de réservation donnée mot pour mot par le skill
    preparer-une-modification (section 7), lue dans le skill."""
    text = skill_text("preparer-une-modification")
    start = text.index("Place réservée, en préparation")
    block = text[start : text.index("```", start)]
    assert "- [ ] Archive des conversations" in block
    return block


def test_reservation_description_of_the_skill_defers_nothing() -> None:
    assert pr_followup.deferred_steps(reservation_description()) == set()


def test_github_unreachable_refuses_with_an_explanation(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, CREATE, URL)
    github.answers = False
    decision, reason = repo.command(PUSH)
    assert decision == "deny" and "gh auth status" in reason


def test_other_branches_are_not_concerned(repo: Workspace, github: FakeGitHub) -> None:
    shell(repo, CREATE, URL)
    assert repo.command("git push origin feat/autre") == (None, "")
    assert github.calls == 0


def test_unreadable_state_refuses_the_push(repo: Workspace) -> None:
    repo.followups.parent.mkdir(parents=True, exist_ok=True)
    repo.followups.write_text("{pas du json", "utf-8")
    decision, reason = repo.command(PUSH)
    assert decision == "deny" and "ne se lit pas" in reason


def test_boost_branch_does_not_need_the_rename(
    workspace: Workspace, github: FakeGitHub
) -> None:
    branch = "boost/essai/a"
    git(workspace.repo, "switch", "--quiet", "-c", branch)
    shell(
        workspace,
        f"gh pr create --head {branch} --base feat/base --title t --body-file d.md",
        URL,
    )
    commit(workspace, "docs/archives/conversations/c.md", "x\n", "archive")
    commit(workspace, "docs/consommation-ia/t.csv", "x\n", "jetons")
    commit(workspace, "docs/bienvenue.md", f"- #{NUMBER}\n", "bienvenue")
    # Hors mode boosté, une branche boost/ demande confirmation, sans refus.
    decision, _ = workspace.command(f"git push origin {branch}")
    assert decision == "ask"


# --- Réservation de sa place dans la pile -------------------------------------------


def test_reservation_reminds_only_the_rename(repo: Workspace) -> None:
    shown = shell(repo, RESERVE, URL)
    assert shown is not None
    assert f"Place réservée par la PR #{NUMBER}" in shown
    assert "--remove-label en-preparation" in shown


def test_reservation_requires_the_rename_before_work_pushes(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, RESERVE, URL)
    decision, reason = repo.command(PUSH)
    assert decision == "deny" and "renommage" in reason
    assert "archive des conversations" not in reason
    rename(repo, f"PR #{NUMBER} : sujet")
    github.labels = ["en-preparation"]
    commit(repo, "backend/code.py", "plus de code\n", "feat: suite du travail")
    assert repo.command(PUSH) == (None, "")


def test_passage_to_ready_starts_the_whole_followup(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, RESERVE, URL)
    rename(repo, f"PR #{NUMBER} : sujet")
    commit(
        repo, "docs/archives/conversations/c.md", "x\n", "archive pendant le travail"
    )
    shown = shell(
        repo,
        f'gh pr edit {NUMBER} --remove-label en-preparation --title "titre" '
        "--body-file d.md",
    )
    assert shown is not None and f"PR #{NUMBER} ouverte" in shown
    decision, reason = repo.command(PUSH)
    assert decision == "deny"
    assert "renommage" not in reason  # déjà fait à la réservation
    assert "archive des conversations" in reason  # l'archive d'avant ne compte pas
    do_whole_followup(repo)
    assert repo.command(PUSH) == (None, "")


def test_passage_unseen_by_the_hook_is_found_on_github(
    repo: Workspace, github: FakeGitHub
) -> None:
    shell(repo, RESERVE, URL)
    rename(repo, f"PR #{NUMBER} : sujet")
    github.labels = []  # étiquette retirée hors de la vue du hook
    decision, reason = repo.command(PUSH)
    assert decision == "deny" and "jetons" in reason


def test_edit_without_removing_the_label_starts_nothing(repo: Workspace) -> None:
    shell(repo, RESERVE, URL)
    assert shell(repo, f"gh pr edit {NUMBER} --add-label autre") is None


def test_passage_with_url_and_other_conversation_state(repo: Workspace) -> None:
    shown = shell(
        repo,
        f"gh pr edit https://github.com/exemple/depot/pull/{NUMBER} "
        "--remove-label=en-preparation,autre",
    )
    assert shown is not None and f"PR #{NUMBER} ouverte (branche {BRANCH})" in shown


# --- Réglage de Claude Code ---------------------------------------------------------


def test_settings_run_the_followup_hook_after_pr_commands_and_rename() -> None:
    """Lancé après `gh pr create`, `new` et `edit` seulement (pas après chaque
    `gh pr view`), par les mêmes outils que push_guard.py, et après un
    renommage ; en panne, il ne bloque rien (`|| exit 1`)."""
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    seen: dict[str, set[str | None]] = {}
    for group in settings["hooks"]["PostToolUse"]:
        for hook in group["hooks"]:
            assert "pr_followup_guard.py" in hook["command"]
            assert hook["command"].endswith("|| exit 1")
            seen.setdefault(group["matcher"], set()).add(hook.get("if"))
    assert seen == {
        "Bash": {"Bash(*pr create*)", "Bash(*pr new*)", "Bash(*pr edit*)"},
        "PowerShell": {
            "PowerShell(*pr create*)",
            "PowerShell(*pr new*)",
            "PowerShell(*pr edit*)",
        },
        "Monitor|mcp__terminal__run_in_terminal"
        "|mcp__ccd_session_mgmt__set_session_title": {None},
    }


def test_reserved_label_is_the_one_of_the_stack_check() -> None:
    """Même étiquette que le contrôle de la pile, qui ne peut pas être importé
    ici (dossier du skill) : le changer d'un seul côté casserait l'un des deux."""
    stack_check = (
        SETTINGS.parent / "skills" / "archiver-les-conversations" / "stack_check.py"
    )
    text = stack_check.read_text(encoding="utf-8")
    assert f'"{pr_followup.RESERVED_LABEL}"' in text


def test_a_finished_followup_leaves_the_state(
    repo: Workspace, github: FakeGitHub
) -> None:
    """Suite finie : la PR sort de l'état, les envois suivants ne lisent plus
    GitHub ni Git."""
    shell(repo, CREATE, URL)
    do_whole_followup(repo)
    assert repo.command(PUSH) == (None, "")
    assert pr_followup.load(repo.followups) == {}
    git(repo.repo, "reset", "--quiet", "--hard", "HEAD~3")
    assert repo.command(PUSH) == (None, "")
    assert github.calls == 0


def test_edit_option_values_are_not_taken_for_the_number(repo: Workspace) -> None:
    shown = shell(repo, f"gh pr edit --title 5 {NUMBER} --remove-label en-preparation")
    assert shown is not None and f"PR #{NUMBER} ouverte" in shown


def test_opening_from_the_app_terminal_is_followed_too(repo: Workspace) -> None:
    shown = post(
        repo,
        "mcp__terminal__run_in_terminal",
        {"command": CREATE, "cwd": str(repo.repo)},
        URL,
    )
    assert shown is not None and f"PR #{NUMBER} ouverte" in shown


def test_edit_by_full_path_to_gh_is_seen(repo: Workspace) -> None:
    shown = shell(
        repo,
        f"C:/outils/gh.exe pr edit {NUMBER} --remove-label en-preparation",
        tool="PowerShell",
    )
    assert shown is not None and f"PR #{NUMBER} ouverte" in shown


def test_a_refused_push_keeps_the_followup(
    workspace: Workspace, github: FakeGitHub
) -> None:
    """Suite finie, mais envoi refusé pour une autre raison (vers main) : la PR
    reste dans l'état, l'écriture n'a lieu qu'après un envoi accepté."""
    git(workspace.repo, "switch", "--quiet", "-c", "main")
    shell(
        workspace,
        "gh pr create --head main --base feat/base --title t --body-file d.md",
        URL,
    )
    do_whole_followup(workspace)
    decision, _ = workspace.command("git push origin main")
    assert decision == "deny"
    assert "main" in pr_followup.load(workspace.followups)
