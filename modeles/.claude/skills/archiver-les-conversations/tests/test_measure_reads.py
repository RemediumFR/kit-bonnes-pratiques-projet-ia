"""Tests de la mesure des lectures, sur des conversations fictives."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import measure_reads as mr
import pytest

ROOT = "C:/Users/Camille/Depot"
WORKTREE = f"{ROOT}/.claude/worktrees/feat-exemple-1a2b3c"
# Texte repère : il ne doit jamais sortir du script.
MARKER = "Phrase-repère-Dupont-IBAN-FR7612345"


class Conversation:
    """Construit un fichier de conversation fictif, ligne par ligne."""

    def __init__(self, start: str = "2026-11-20T09:00:00.000Z") -> None:
        self.lines: list[dict[str, Any]] = [
            {"type": "user", "timestamp": start, "message": {"content": MARKER}}
        ]
        self.answers = 0
        self.tools = 0

    def answer(self, context: int = 1000, *tools: dict[str, Any]) -> list[str]:
        """Une réponse de Claude ; `tools` : ses appels d'outils (nom, entrée)."""
        self.answers += 1
        ids = []
        content: list[dict[str, Any]] = [{"type": "text", "text": MARKER}]
        for tool in tools:
            self.tools += 1
            ids.append(f"outil-{self.tools}")
            content.append({"type": "tool_use", "id": ids[-1], **tool})
        self.lines.append(
            {
                "type": "assistant",
                "message": {
                    "id": f"reponse-{self.answers}",
                    "content": content,
                    "usage": {
                        "input_tokens": context,
                        "cache_read_input_tokens": 0,
                        "cache_creation_input_tokens": 0,
                        "output_tokens": 10,
                    },
                },
            }
        )
        return ids

    def result(self, tool_id: str, text: str, **extra: Any) -> None:
        self.lines.append(
            {
                "type": "user",
                "message": {
                    "content": [
                        {"type": "tool_result", "tool_use_id": tool_id, "content": text}
                    ]
                },
                **extra,
            }
        )

    def skill(self, name: str) -> None:
        (tool_id,) = self.answer(1000, {"name": "Skill", "input": {"skill": name}})
        self.result(tool_id, "Launching skill")
        self.lines.append(
            {"type": "user", "isMeta": True, "message": {"content": "x" * 400}}
        )

    def read(self, path: str, text: str = "y" * 400, **extra: Any) -> None:
        (tool_id,) = self.answer(
            1000, {"name": "Read", "input": {"file_path": path, **extra}}
        )
        self.result(tool_id, text)

    def edit(self, path: str) -> None:
        (tool_id,) = self.answer(1000, {"name": "Edit", "input": {"file_path": path}})
        self.result(tool_id, "ok")

    def write(self, folder: Path, name: str = "conversation.jsonl") -> Path:
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "\n".join(json.dumps(line, ensure_ascii=False) for line in self.lines),
            encoding="utf-8",
        )
        return path


def parse(conversation: Conversation, tmp_path: Path) -> mr.Conversation:
    parsed = mr.parse_conversation(conversation.write(tmp_path), roots=[ROOT])
    assert parsed is not None  # sans période, une conversation est toujours rendue
    return parsed


def parse_file(path: Path, include_sidechain: bool = False) -> mr.Conversation:
    parsed = mr.parse_conversation(path, include_sidechain)
    assert parsed is not None  # sans période, une conversation est toujours rendue
    return parsed


# --- Chemins ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (f"{WORKTREE}/docs/outils.md", "docs/outils.md"),
        ("C:\\Users\\Camille\\Depot\\backend\\models.py", "backend/models.py"),
        ("c:/users/camille/depot/CLAUDE.md", "CLAUDE.md"),
        ("docs/guide-git.md", "docs/guide-git.md"),
    ],
)
def test_relative_path_inside_the_repository(path: str, expected: str) -> None:
    assert mr.relative_path(path, [ROOT]) == expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("C:/Users/Camille/Downloads/Dupont-releve.pdf", mr.OUTSIDE),
        ("C:/Temp/claude/abc/scratchpad/notes-Dupont.txt", mr.SCRATCH),
        ("C:/Users/Camille/.claude/projects/x/memory/profil.md", mr.MEMORY),
        ("../ailleurs/fichier.md", mr.OUTSIDE),
        ("/home/camille/fichier.md", mr.OUTSIDE),
    ],
)
def test_relative_path_outside_never_shows_the_file_name(
    path: str, expected: str
) -> None:
    assert mr.relative_path(path, [ROOT]) == expected


def test_category() -> None:
    assert mr.category("docs/archives/vieux.md") == "docs/archives"
    assert mr.category("docs/outils.md") == "docs"
    assert mr.category(".claude/skills/x/SKILL.md") == "skill (lu comme fichier)"
    assert mr.category(".claude/hooks/x.py") == ".claude (hooks, scripts…)"
    assert mr.category("backend/clients/models.py") == "code et config"
    assert mr.category(mr.OUTSIDE) == mr.OUTSIDE


# --- Lecture d'une conversation --------------------------------------------


def test_answers_written_on_several_lines_count_once(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.answer(5000)
    conversation.lines.append(dict(conversation.lines[-1]))  # même réponse, recopiée
    conversation.answer(7000)
    parsed = parse(conversation, tmp_path)
    assert parsed.answers == 2
    assert parsed.first_context == 5000
    assert parsed.context_total == 12000


def test_reads_edits_and_skills_are_recorded_in_order(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.skill("preparer-une-modification")
    conversation.read(f"{WORKTREE}/docs/outils.md")
    conversation.edit(f"{WORKTREE}/backend/clients/models.py")
    conversation.read(f"{WORKTREE}/backend/clients/models.py", offset=10, limit=5)
    parsed = parse(conversation, tmp_path)

    kinds = [(event.kind, event.target, event.before_edit) for event in parsed.events]
    assert kinds == [
        ("skill", "preparer-une-modification", True),
        ("read", "docs/outils.md", True),
        ("read", "backend/clients/models.py", False),
    ]
    assert parsed.edited_files == {"backend/clients/models.py"}
    assert parsed.events[1].partial is False
    assert parsed.events[2].partial is True
    assert parsed.events[2].for_edit is True
    assert parsed.events[1].tokens == 100  # 400 octets / 4


def test_partial_read_known_from_the_number_of_lines(tmp_path: Path) -> None:
    conversation = Conversation()
    (tool_id,) = conversation.answer(
        1000, {"name": "Read", "input": {"file_path": f"{WORKTREE}/CLAUDE.md"}}
    )
    conversation.result(
        tool_id, "texte", toolUseResult={"file": {"numLines": 2000, "totalLines": 2500}}
    )
    assert parse(conversation, tmp_path).events[0].partial is True


def test_command_reading_two_documents_shares_its_size(tmp_path: Path) -> None:
    conversation = Conversation()
    command = "git show origin/main:docs/outils.md; sed -n 1,9p CLAUDE.md"
    (tool_id,) = conversation.answer(
        1000, {"name": "Bash", "input": {"command": command}}
    )
    conversation.result(tool_id, "z" * 800)
    events = parse(conversation, tmp_path).events
    assert sorted((e.target, e.tokens, e.kind) for e in events) == [
        ("CLAUDE.md", 100, "read_cmd"),
        ("docs/outils.md", 100, "read_cmd"),
    ]


def command_targets(
    command: str, tmp_path: Path, roots: list[str] | None = None
) -> list[tuple[str, str]]:
    """Lectures relevées dans une conversation qui ne lance que `command`."""
    conversation = Conversation()
    (tool_id,) = conversation.answer(
        1000, {"name": "Bash", "input": {"command": command}}
    )
    conversation.result(tool_id, "z" * 400)
    parsed = mr.parse_conversation(
        conversation.write(tmp_path), roots=[ROOT] if roots is None else roots
    )
    assert parsed is not None
    return [(event.kind, event.target) for event in parsed.events]


@pytest.mark.parametrize(
    ("command", "target"),
    [
        ("git show origin/main:docs/outils.md", "docs/outils.md"),
        ("cat docs/outils.md", "docs/outils.md"),
        ("cat ./docs/outils.md", "docs/outils.md"),
        (f'cat "{ROOT}/docs/outils.md"', "docs/outils.md"),
        ("cat /c/Users/Camille/Depot/docs/outils.md", "docs/outils.md"),
        ("Get-Content C:\\Users\\Camille\\Depot\\docs\\outils.md", "docs/outils.md"),
        (f"sed -n 1,9p {WORKTREE}/CLAUDE.md", "CLAUDE.md"),
        (f"head {WORKTREE}/.claude/skills/x/SKILL.md", ".claude/skills/x/SKILL.md"),
        ("cat frontend/CLAUDE.md", "frontend/CLAUDE.md"),
        ("git show HEAD:frontend/CLAUDE.md", "frontend/CLAUDE.md"),
        (f'echo "a" && cat "{ROOT}/docs/outils.md"', "docs/outils.md"),
        ('git commit -m "l\'archive" && cat docs/outils.md', "docs/outils.md"),
        ('bash -c "cat docs/outils.md"', "docs/outils.md"),
    ],
)
def test_command_on_a_repository_document_names_it(
    tmp_path: Path, command: str, target: str
) -> None:
    assert command_targets(command, tmp_path) == [("read_cmd", target)]


def test_path_through_a_variable_is_not_counted_as_a_document(
    tmp_path: Path,
) -> None:
    """`$W` peut mener n'importe où : le chemin n'est ni nommé comme un
    document, ni compté comme tel."""
    ((kind, target),) = command_targets('cat "$W/docs/outils.md"', tmp_path)
    assert kind == "read_cmd"
    assert mr.category(target) not in mr.DOCUMENTS


def test_repository_folder_with_a_space_is_recognized(tmp_path: Path) -> None:
    root = "C:/Users/Camille Martin/Depot"
    command = f'cat "{root}/docs/outils.md"'
    assert command_targets(command, tmp_path, [root]) == [
        ("read_cmd", "docs/outils.md")
    ]


@pytest.mark.parametrize(
    "command",
    [
        'cat "C:/Users/Camille/Clients/docs/Bilan-Dupont.md"',
        "Get-Content C:\\Users\\Camille\\Clients\\docs\\Bilan-Dupont.md",
        'cat "C:/Users/Jean Dupont/docs/Bilan-Dupont.md"',
        "head /home/camille/docs/Bilan-Dupont.md",
        "sed -n 1,9p ../ailleurs/docs/Bilan-Dupont.md",
        "cat C:/Users/Camille/Depot-copie/docs/Bilan-Dupont.md",
    ],
)
def test_command_on_a_document_outside_the_repository_hides_its_name(
    tmp_path: Path, command: str
) -> None:
    """Comme pour l'outil Read : un fichier hors du dépôt n'est désigné que par
    sa catégorie, son nom pouvant porter une donnée personnelle."""
    assert command_targets(command, tmp_path) == [("read_cmd", mr.OUTSIDE)]


def test_end_of_another_name_is_not_a_document(tmp_path: Path) -> None:
    assert command_targets("cat mydocs/notes.md", tmp_path) == []


@pytest.mark.parametrize(
    ("name", "shown"),
    [
        ("preparer-une-modification", "preparer-une-modification"),
        ("anthropic-skills:docx", "anthropic-skills:docx"),
        ("Bilan de Jean Dupont", mr.UNKNOWN_SKILL),
        ("x" * 65, mr.UNKNOWN_SKILL),
    ],
)
def test_skill_name_is_shown_only_when_it_looks_like_one(
    tmp_path: Path, name: str, shown: str
) -> None:
    """Le nom passé à l'outil Skill vient de la conversation : un texte qui
    n'a pas la forme d'un nom de skill n'est pas affiché."""
    conversation = Conversation()
    conversation.skill(name)
    assert [(e.kind, e.target) for e in parse(conversation, tmp_path).events] == [
        ("skill", shown)
    ]


def test_boolean_counter_is_not_a_number(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.answer(5000)
    conversation.lines[-1]["message"]["usage"]["cache_read_input_tokens"] = True
    assert parse(conversation, tmp_path).context_total == 5000


def test_conversation_begun_too_early_is_left_unread(tmp_path: Path) -> None:
    conversation = Conversation("2026-11-10T09:00:00.000Z")
    conversation.answer()
    path = conversation.write(tmp_path)
    limit = datetime(2026, 11, 20, tzinfo=UTC)
    assert mr.parse_conversation(path, not_before=limit) is None
    assert parse_file(path).answers == 1


def test_conversation_without_a_date_is_outside_any_period(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.answer()
    for line in conversation.lines:
        line.pop("timestamp", None)
    path = conversation.write(tmp_path)
    limit = datetime(2026, 11, 20, tzinfo=UTC)
    assert mr.parse_conversation(path, not_before=limit) is None
    assert mr.load_conversations([tmp_path], None)[0] != []


def test_command_without_a_reading_verb_is_not_a_reading(tmp_path: Path) -> None:
    conversation = Conversation()
    (tool_id,) = conversation.answer(
        1000, {"name": "Bash", "input": {"command": "git add docs/outils.md"}}
    )
    conversation.result(tool_id, "")
    assert parse(conversation, tmp_path).events == []


def test_subagent_lines_are_skipped_unless_asked(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.answer(1000)
    conversation.lines[-1]["isSidechain"] = True
    path = conversation.write(tmp_path)
    assert parse_file(path).answers == 0
    assert parse_file(path, include_sidechain=True).answers == 1


def test_unreadable_lines_are_skipped(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.answer(1000)
    path = conversation.write(tmp_path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n{pas du json\n[1, 2]\n")
    assert parse_file(path).answers == 1


def test_reread_stops_at_the_automatic_summary(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.read(f"{WORKTREE}/docs/outils.md")  # réponse 1, 100 jetons
    conversation.answer()  # réponse 2
    conversation.lines.append({"type": "system", "subtype": "compact_boundary"})
    conversation.answer()  # réponse 3, après le résumé
    parsed = parse(conversation, tmp_path)
    # Relu par la réponse 2 seulement : le résumé remplace la lecture.
    assert mr.reread(parsed, parsed.events[0]) == 100


# --- Rapports ----------------------------------------------------------------


def test_expected_skill_opened_by_the_tool_or_by_reading_its_file(
    tmp_path: Path,
) -> None:
    by_tool = Conversation()
    by_tool.skill("ecrire-des-tests")
    by_tool.edit(f"{WORKTREE}/backend/tests/clients/test_api.py")
    by_file = Conversation()
    by_file.read(f"{WORKTREE}/.claude/skills/ecrire-des-tests/SKILL.md")
    by_file.edit(f"{WORKTREE}/backend/tests/clients/test_api.py")
    forgotten = Conversation()
    forgotten.edit(f"{WORKTREE}/backend/tests/clients/test_api.py")
    conversations = [
        parse(conversation, tmp_path / name)
        for name, conversation in (("a", by_tool), ("b", by_file), ("c", forgotten))
    ]
    lines = mr.report_skills(conversations)
    assert any("modifie des tests pytest (3 conversations)" in line for line in lines)
    assert any("ecrire-des-tests : 2/3" in line for line in lines)


def test_skill_file_read_to_edit_it_is_not_an_opening(tmp_path: Path) -> None:
    conversation = Conversation()
    skill_file = f"{WORKTREE}/.claude/skills/ecrire-des-tests/SKILL.md"
    conversation.read(skill_file)
    conversation.edit(skill_file)
    assert not mr.skill_opened(parse(conversation, tmp_path), "ecrire-des-tests")


def test_report_context_measures_the_starting_load(tmp_path: Path) -> None:
    conversation = Conversation()
    conversation.answer(80_000)
    conversation.answer(90_000)
    lines = mr.report_context([parse(conversation, tmp_path)])
    assert "médiane 80 k jetons" in lines[0]
    # 80 000 × 2 réponses sur 170 000 relus.
    assert "94%" in lines[1]


def test_since_keeps_only_recent_conversations(tmp_path: Path) -> None:
    recent = Conversation("2026-11-25T09:00:00.000Z")
    recent.answer()
    recent.write(tmp_path, "recente.jsonl")
    old = Conversation("2026-11-10T09:00:00.000Z")
    old.answer()
    old.write(tmp_path, "ancienne.jsonl")
    kept, _ = mr.load_conversations([tmp_path], date(2026, 11, 20))
    assert len(kept) == 1
    everything, _ = mr.load_conversations([tmp_path], None)
    assert len(everything) == 2


def test_subagent_files_are_read_apart(tmp_path: Path) -> None:
    main = Conversation()
    main.answer()
    main.write(tmp_path, "principale.jsonl")
    sub = Conversation()
    sub.answer()
    for line in sub.lines:
        line["isSidechain"] = True
    sub.write(tmp_path / "principale" / "subagents", "agent-1.jsonl")
    conversations, subagents = mr.load_conversations([tmp_path], None)
    assert (len(conversations), len(subagents)) == (1, 1)


# --- Ligne de commande ---------------------------------------------------------


def test_output_never_contains_the_conversation_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    conversation = Conversation()
    conversation.read(f"{WORKTREE}/docs/outils.md", text=MARKER)
    conversation.read(f"C:/Users/Camille/Documents/{MARKER}.pdf", text=MARKER)
    (tool_id,) = conversation.answer(
        1000, {"name": "Bash", "input": {"command": f"echo {MARKER} && cat CLAUDE.md"}}
    )
    conversation.result(tool_id, MARKER)
    (tool_id,) = conversation.answer(
        1000,
        {"name": "Bash", "input": {"command": "cat C:/Clients/docs/Bilan-Dupont.md"}},
    )
    conversation.result(tool_id, MARKER)
    conversation.skill("preparer-une-modification")
    conversation.edit(f"{WORKTREE}/backend/clients/models.py")
    conversation.write(tmp_path)

    assert mr.main(["--source", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "docs/outils.md" in output  # le rapport a bien été produit
    assert "Phrase-repère" not in output
    assert "Dupont" not in output


def test_missing_source_folder_fails_cleanly(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mr.main(["--source", str(tmp_path / "absent")]) == 1
    assert "introuvable" in capsys.readouterr().err


def test_no_conversation_to_measure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert mr.main(["--source", str(tmp_path), "--report", "skills"]) == 0
    assert "Aucune conversation" in capsys.readouterr().out
