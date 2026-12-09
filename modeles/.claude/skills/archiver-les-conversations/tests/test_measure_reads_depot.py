"""Tests du rapport `skills` sur les consignes du dépôt (DEPOT.md, à l'essai) et
des dossiers du code lus dans `.claude/kit.toml` (measure_reads.py).

Fichier à part de test_measure_reads.py, dont il reprend la conversation fictive :
les fichiers de tests existants ne changent pas dans ce chantier.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import measure_reads as mr
import pytest
from test_measure_reads import WORKTREE, Conversation, parse

SKILL = "preparer-la-pr"
SKILL_FILE = f"{WORKTREE}/.claude/skills/{SKILL}/SKILL.md"
DEPOT_FILE = f"{WORKTREE}/.claude/skills/{SKILL}/DEPOT.md"
SECTION = "== DEPOT.md lu après l'ouverture de son skill"


def command(conversation: Conversation, text: str) -> None:
    """Une commande lancée par Claude, qui lit des fichiers."""
    tool: dict[str, Any] = {"name": "Bash", "input": {"command": text}}
    (tool_id,) = conversation.answer(1000, tool)
    conversation.result(tool_id, "y" * 800)


def depot_line(conversations: list[mr.Conversation], skills: list[str]) -> list[str]:
    lines = mr.report_skills(conversations, depot_skills=skills)
    start = next(i for i, line in enumerate(lines) if line.startswith(SECTION))
    return lines[start:]


# --- Lecture des DEPOT.md -----------------------------------------------------------------


def test_depot_md_is_a_document_of_its_own_category() -> None:
    assert mr.category(".claude/skills/x/DEPOT.md") == mr.DEPOT_CATEGORY
    assert mr.DEPOT_CATEGORY in mr.DOCUMENTS
    # Les autres catégories ne changent pas.
    assert mr.category(".claude/skills/x/SKILL.md") == "skill (lu comme fichier)"
    assert mr.category(".claude/skills/x/autre.md") == ".claude (hooks, scripts…)"


def test_depot_md_read_by_the_tool_right_after_its_skill(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.skill(SKILL)
    conversation.read(DEPOT_FILE)
    lines = depot_line([parse(conversation, tmp_path)], [SKILL])
    assert lines[0] == f"{SECTION} (DEPOT.md présents aujourd'hui : 1)"
    assert lines[1] == (
        f"- {SKILL} : ouvert dans 1 conversations ; DEPOT.md lu ensuite : 1 ; "
        "dont aussitôt : 1"
    )


def test_depot_md_read_in_the_same_command_as_its_skill(tmp_path: Path) -> None:
    """Une seule commande lit les deux fichiers : DEPOT.md est rangé avant
    SKILL.md (ordre alphabétique), mais dans la même réponse : lu aussitôt."""
    conversation = Conversation()
    command(
        conversation,
        f"cat {WORKTREE}/.claude/skills/{SKILL}/SKILL.md "
        f"{WORKTREE}/.claude/skills/{SKILL}/DEPOT.md",
    )
    parsed = parse(conversation, tmp_path)
    targets = [event.target for event in parsed.events if event.kind == "read_cmd"]
    assert targets == [
        f".claude/skills/{SKILL}/DEPOT.md",
        f".claude/skills/{SKILL}/SKILL.md",
    ]
    assert depot_line([parsed], [SKILL])[1].endswith(
        "ouvert dans 1 conversations ; DEPOT.md lu ensuite : 1 ; dont aussitôt : 1"
    )


def test_depot_md_read_later_is_not_at_once(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.skill(SKILL)
    conversation.answer()
    conversation.answer()
    conversation.read(DEPOT_FILE)
    assert depot_line([parse(conversation, tmp_path)], [SKILL])[1].endswith(
        "DEPOT.md lu ensuite : 1 ; dont aussitôt : 0"
    )


def test_depot_md_never_read(tmp_path: Path) -> None:
    opened = Conversation()
    opened.read(SKILL_FILE)
    opened.answer()
    other = Conversation()
    other.answer()
    conversations = [parse(opened, tmp_path / "a"), parse(other, tmp_path / "b")]
    assert depot_line(conversations, [SKILL])[1] == (
        f"- {SKILL} : ouvert dans 1 conversations ; DEPOT.md lu ensuite : 0 ; "
        "dont aussitôt : 0"
    )


def test_depot_md_read_before_its_skill_does_not_count(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.read(DEPOT_FILE)
    conversation.answer()
    conversation.skill(SKILL)
    assert depot_line([parse(conversation, tmp_path)], [SKILL])[1].endswith(
        "DEPOT.md lu ensuite : 0 ; dont aussitôt : 0"
    )


def test_depot_md_read_to_edit_it_is_not_counted(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.skill(SKILL)
    conversation.read(DEPOT_FILE)
    conversation.edit(DEPOT_FILE)
    assert depot_line([parse(conversation, tmp_path)], [SKILL])[1].endswith(
        "DEPOT.md lu ensuite : 0 ; dont aussitôt : 0"
    )


def test_without_depot_md_the_section_says_so_and_earlier_sections_are_unchanged(
    tmp_path: Path,
) -> None:
    conversation = Conversation()
    conversation.skill("ecrire-des-tests")
    conversation.edit(f"{WORKTREE}/backend/tests/clients/test_api.py")
    parsed = [parse(conversation, tmp_path)]
    lines = mr.report_skills(parsed, depot_skills=[])
    assert lines[-2:] == [
        f"{SECTION} (DEPOT.md présents aujourd'hui : 0)",
        "Aucun DEPOT.md dans ce dépôt.",
    ]
    # Les sections d'avant : les mêmes lignes, une ligne vide puis la section.
    before = lines[: lines.index(f"{SECTION} (DEPOT.md présents aujourd'hui : 0)") - 1]
    assert before[0] == "== Skill attendu ouvert (outil Skill ou lecture du SKILL.md)"
    assert (
        "- modifie des tests pytest (1 conversations) : ecrire-des-tests : 1/1"
        in before
    )
    assert not any("DEPOT" in line for line in before)


def test_the_limit_of_the_measure_is_shown(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.answer()
    lines = depot_line([parse(conversation, tmp_path)], [SKILL])
    assert lines[-1].startswith("Limite : les DEPOT.md sont ceux du dossier")
    assert "--since" in lines[-1]


def test_skills_with_depot_lists_the_folder(tmp_path: Path) -> None:
    for name in ("b-skill", "a-skill"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "DEPOT.md").write_text("# Consignes\n", encoding="utf-8")
    (tmp_path / "sans-depot").mkdir()
    assert mr.skills_with_depot(tmp_path) == ["a-skill", "b-skill"]
    assert mr.skills_with_depot(tmp_path / "absent") == []


def test_the_kit_itself_has_no_depot_md() -> None:
    """Le kit ne livre aucun DEPOT.md : chaque dépôt écrit les siens."""
    assert mr.skills_with_depot() == []


# --- Dossiers du code lus dans kit.toml ------------------------------------------------------


@pytest.mark.parametrize(
    ("folders", "path", "expected"),
    [
        (("backend",), "backend/clients/models.py", True),
        (("backend",), "src/clients/models.py", False),
        (("src", "services/api"), "services/api/models.py", True),
        (("src", "services/api"), "backend/clients/models.py", False),
        (("services/api/",), "services/api/tests/test_x.py", True),
        (("./backend",), "backend/clients/models.py", True),
        (("backend//clients",), "backend/clients/models.py", True),
        (("backend\\clients",), "backend/clients/models.py", True),
        (("./backend",), "src/backend/models.py", False),
    ],
)
def test_backend_follows_the_code_folders(
    folders: tuple[str, ...], path: str, expected: bool
) -> None:
    assert mr._backend(path, folders) is expected


def test_case_is_ignored_only_when_asked() -> None:
    """Dossiers lus dans kit.toml : casse ignorée, comme le rappel de skill.
    Sans kit.toml, la comparaison d'avant, sensible à la casse."""
    assert mr._backend("Backend/models.py", ("backend",), ignore_case=True)
    assert mr._backend("backend/models.py", ("Backend",), ignore_case=True)
    assert not mr._backend("Backend/models.py", ("backend",))


def test_skills_report_reads_the_code_folders_of_kit_toml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    kit = tmp_path / "kit.toml"
    kit.write_text(
        '[kit]\nschema = 1\ncommit = "0123456789abcdef0123456789abcdef01234567"\n'
        'date_import = "01/01/2026"\n[projet]\nnom = "essai"\ndossiers_code = ["src"]\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("KIT_TOML", str(kit))
    conversation = Conversation()
    conversation.edit(f"{WORKTREE}/src/tests/test_x.py")
    parsed = [parse(conversation, tmp_path / "c")]
    lines = mr.REPORTS["skills"](parsed, [])
    assert (
        "- modifie des tests pytest (1 conversations) : ecrire-des-tests : 0/1" in lines
    )
    # Dossier écrit avec une autre casse dans kit.toml : retrouvé quand même.
    kit.write_text(
        kit.read_text(encoding="utf-8").replace('["src"]', '["SRC"]'), encoding="utf-8"
    )
    lines = mr.REPORTS["skills"](parsed, [])
    assert (
        "- modifie des tests pytest (1 conversations) : ecrire-des-tests : 0/1" in lines
    )
    # Sans kit.toml (valeurs du kit) : « src » n'est pas du code backend.
    monkeypatch.setenv("KIT_TOML", str(tmp_path / "absent.toml"))
    lines = mr.REPORTS["skills"](parsed, [])
    assert (
        "- modifie des tests pytest (0 conversations) : ecrire-des-tests : 0/0" in lines
    )
