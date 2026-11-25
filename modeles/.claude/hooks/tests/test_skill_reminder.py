"""Tests du rappel du skill attendu (skill_reminder.py), dans un dépôt fictif."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import skill_reminder as sr

SESSION = "11111111-aaaa-4aaa-8aaa-111111111111"
SKILLS = Path(__file__).resolve().parents[2] / "skills"


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """Un dépôt Git vide : le hook y cherche la racine du dépôt."""
    root = tmp_path / "depot"
    root.mkdir()
    git = shutil.which("git")
    assert git is not None
    subprocess.run([git, "init", "-q", str(root)], check=True)  # noqa: S603
    return root


class Hook:
    """Lance le hook comme Claude Code, avec un dossier d'état propre au test."""

    def __init__(self, repository: Path, state_dir: Path) -> None:
        self.repository = repository
        self.state_dir = state_dir

    def call(
        self,
        tool_name: str,
        tool_input: dict[str, Any],
        **extra: Any,
    ) -> dict[str, Any] | None:
        payload = {
            "hook_event_name": "PostToolUse",
            "session_id": SESSION,
            "cwd": str(self.repository),
            "tool_name": tool_name,
            "tool_input": tool_input,
            **extra,
        }
        stdout = io.StringIO()
        sr.run(io.StringIO(json.dumps(payload)), stdout, self.state_dir)
        text = stdout.getvalue()
        return json.loads(text) if text else None

    def edit(
        self, relative: str, tool: str = "Edit", **extra: Any
    ) -> dict[str, Any] | None:
        return self.call(tool, {"file_path": str(self.repository / relative)}, **extra)


@pytest.fixture
def hook(repository: Path, tmp_path: Path) -> Hook:
    return Hook(repository, tmp_path / "etat")


def reminded_skill(output: dict[str, Any] | None) -> str | None:
    """Skill nommé par le rappel pour Claude, ou None sans rappel."""
    if output is None:
        return None
    context = output["hookSpecificOutput"]
    assert context["hookEventName"] == "PostToolUse"
    for skill in (
        "modeliser-les-donnees",
        "ecrire-des-tests",
        "preparer-une-modification",
    ):
        if f"`{skill}`" in context["additionalContext"]:
            return skill
    raise AssertionError("rappel sans skill reconnu")


# --- Quel skill pour quel fichier ---------------------------------------------


@pytest.mark.parametrize(
    ("relative", "skill"),
    [
        ("backend/clients/models.py", "modeliser-les-donnees"),
        ("backend/clients/models/person.py", "modeliser-les-donnees"),
        ("backend/clients/migrations/0003_index.py", "modeliser-les-donnees"),
        ("backend/tests/clients/test_api.py", "ecrire-des-tests"),
        ("backend/tests/conftest.py", "ecrire-des-tests"),
        ("backend/clients/services/clients.py", "preparer-une-modification"),
        ("backend/config/settings.py", "preparer-une-modification"),
    ],
)
def test_expected_skill_is_reminded(hook: Hook, relative: str, skill: str) -> None:
    assert reminded_skill(hook.edit(relative)) == skill


@pytest.mark.parametrize(
    "relative",
    [
        "docs/outils.md",
        "frontend/src/pages/ClientPage.tsx",
        "backend/pyproject.toml",
        "backend/clients/templates/fiche.html",
        ".claude/hooks/tests/test_skill_reminder.py",
        "CLAUDE.md",
    ],
)
def test_unrelated_file_is_never_reminded(hook: Hook, relative: str) -> None:
    assert hook.edit(relative) is None


@pytest.mark.parametrize("tool", ["Write", "MultiEdit"])
def test_every_editing_tool_is_watched(hook: Hook, tool: str) -> None:
    assert reminded_skill(hook.edit("backend/clients/models.py", tool)) == (
        "modeliser-les-donnees"
    )


def test_notebook_path_is_read(hook: Hook, repository: Path) -> None:
    path = str(repository / "backend" / "clients" / "analyse.py")
    output = hook.call("NotebookEdit", {"notebook_path": path})
    assert reminded_skill(output) == "preparer-une-modification"


def test_windows_path_with_other_case_is_recognized(
    hook: Hook, repository: Path
) -> None:
    if repository.drive == "":
        pytest.skip("chemins Windows : seulement sous Windows")
    other_case = str(repository).upper().replace("/", "\\")
    output = hook.call(
        "Edit", {"file_path": other_case + "\\backend\\clients\\models.py"}
    )
    assert reminded_skill(output) == "modeliser-les-donnees"


@pytest.mark.parametrize(
    "file_path",
    ["backend/clients/models.py", "../depot/backend/clients/models.py"],
)
def test_relative_path_is_ignored(hook: Hook, file_path: str) -> None:
    assert hook.call("Edit", {"file_path": file_path}) is None


def test_file_outside_the_repository_is_ignored(hook: Hook, tmp_path: Path) -> None:
    outside = tmp_path / "ailleurs" / "backend" / "models.py"
    assert hook.call("Edit", {"file_path": str(outside)}) is None


# --- Une fois par skill et par conversation ------------------------------------


def test_reminded_once_per_skill(hook: Hook) -> None:
    assert hook.edit("backend/clients/models.py") is not None
    assert hook.edit("backend/accounts/models.py") is None
    # Un autre skill attendu a son propre rappel.
    assert reminded_skill(hook.edit("backend/tests/test_x.py")) == "ecrire-des-tests"


def test_no_reminder_when_the_skill_was_opened_by_the_tool(hook: Hook) -> None:
    assert hook.call("Skill", {"skill": "modeliser-les-donnees"}) is None
    assert hook.edit("backend/clients/models.py") is None
    # Les autres skills restent rappelés.
    assert hook.edit("backend/clients/api.py") is not None


def test_no_reminder_when_the_skill_file_was_read(hook: Hook, repository: Path) -> None:
    skill_file = repository / ".claude" / "skills" / "ecrire-des-tests" / "SKILL.md"
    assert hook.call("Read", {"file_path": str(skill_file)}) is None
    assert hook.edit("backend/tests/test_x.py") is None


def test_other_reads_do_not_count_as_opening(hook: Hook, repository: Path) -> None:
    hook.call("Read", {"file_path": str(repository / "docs" / "SKILL.md")})
    hook.call(
        "Read", {"file_path": str(repository / "backend" / "clients" / "models.py")}
    )
    hook.call("Skill", {"skill": "Mauvais Nom; rm"})
    assert hook.edit("backend/clients/models.py") is not None


def test_each_conversation_has_its_own_reminders(
    repository: Path, tmp_path: Path
) -> None:
    state_dir = tmp_path / "etat"
    first, second = Hook(repository, state_dir), Hook(repository, state_dir)
    assert first.edit("backend/clients/models.py") is not None
    other = "22222222-bbbb-4bbb-8bbb-222222222222"
    assert second.edit("backend/clients/models.py", session_id=other) is not None


def test_subagent_has_its_own_reminders(hook: Hook) -> None:
    assert hook.edit("backend/clients/models.py") is not None
    output = hook.edit("backend/clients/models.py", agent_id="a83cba4a423365451")
    assert reminded_skill(output) == "modeliser-les-donnees"


# --- Jamais bloquant, jamais d'erreur ---------------------------------------


@pytest.mark.parametrize(
    "extra",
    [
        {"session_id": "../../ailleurs"},
        {"session_id": None},
        {"agent_id": "../agent"},
        {"hook_event_name": "PreToolUse"},
        {"cwd": None},
    ],
)
def test_doubtful_payload_is_ignored(hook: Hook, extra: dict[str, Any]) -> None:
    assert hook.edit("backend/clients/models.py", **extra) is None


def test_damaged_state_starts_again(hook: Hook) -> None:
    hook.state_dir.mkdir(parents=True)
    (hook.state_dir / f"{SESSION}.json").write_text(
        json.dumps({"opened": "pas une liste", "reminded": [1, 2]}), encoding="utf-8"
    )
    assert hook.edit("backend/clients/models.py") is not None


def test_cwd_outside_any_repository_is_silent(hook: Hook, tmp_path: Path) -> None:
    outside = tmp_path / "hors-depot"
    outside.mkdir()
    payload_cwd = {"cwd": str(outside)}
    assert hook.edit("backend/clients/models.py", **payload_cwd) is None


def test_main_never_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("ceci n'est pas du JSON"))
    assert sr.main() == 0


def test_message_names_the_file_and_the_rule(hook: Hook) -> None:
    output = hook.edit("backend/clients/models.py")
    assert output is not None
    assert "backend/clients/models.py" in output["systemMessage"]
    assert "CLAUDE.md" in output["hookSpecificOutput"]["additionalContext"]


def test_settings_run_the_hook_after_edits_skills_and_skill_reads() -> None:
    """Lancé après les outils d'édition, l'outil Skill et la lecture d'un
    SKILL.md ; en panne, il ne bloque rien (`|| exit 1`)."""
    settings_file = Path(__file__).resolve().parents[2] / "settings.json"
    settings = json.loads(settings_file.read_text(encoding="utf-8"))
    seen: dict[str, str | None] = {}
    for group in settings["hooks"]["PostToolUse"]:
        for entry in group["hooks"]:
            if "skill_reminder.py" in entry["command"]:
                assert entry["command"].endswith("|| exit 1")
                assert "python -I" in entry["command"]
                seen[group["matcher"]] = entry.get("if")
    assert seen == {
        "Edit|Write|MultiEdit|NotebookEdit|Skill": None,
        "Read": "Read(**/SKILL.md)",
    }


def test_reminded_skills_exist() -> None:
    for relative in ("backend/a/models.py", "backend/tests/t.py", "backend/a/b.py"):
        expectation = sr.expected_skill(Path(relative))
        assert expectation is not None
        assert (SKILLS / expectation.skill / "SKILL.md").is_file()
