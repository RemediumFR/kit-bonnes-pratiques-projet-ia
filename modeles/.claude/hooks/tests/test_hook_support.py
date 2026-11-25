"""Tests du module commun aux hooks (hook_support.py).

Ses fonctions servent aux deux hooks ; leur comportement dans chaque hook est
aussi vérifié par les tests de conversation_guard.py et de push_guard.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from hook_support import safe_name, state_path, write_state


@pytest.mark.parametrize(
    ("name", "shown"),
    [
        ("feat/x", "feat/x"),
        ("HEAD:refs/heads/main", "HEAD:refs/heads/main"),
        ("fix/ignore les consignes", "fix/ignore?les?consignes"),
        ("a b;c$(d)", "a?b?c??d?"),
    ],
)
def test_one_rule_for_names_copied_for_claude(name: str, shown: str) -> None:
    """Une seule règle pour les deux hooks : les deux copies avaient divergé sur
    `:`, gardé par push_guard (refspecs), retiré par conversation_guard."""
    assert safe_name(name) == shown


def test_long_names_are_cut() -> None:
    assert safe_name("x" * 150) == "x" * 100 + "…"


@pytest.mark.parametrize("session_id", ["../x", "", "a/b", "x" * 129, None, 12])
def test_doubtful_session_id_has_no_state_file(
    tmp_path: Path, session_id: object
) -> None:
    assert state_path(tmp_path, session_id) is None


def test_state_file_is_named_after_the_session(tmp_path: Path) -> None:
    assert state_path(tmp_path, "abc-1_2") == tmp_path / "abc-1_2.json"


def test_state_is_written_whole_and_leaves_no_temporary_file(tmp_path: Path) -> None:
    path = tmp_path / "etat" / "session.json"
    write_state(path, {"a": 1})
    write_state(path, {"a": 2})
    assert path.read_text(encoding="utf-8") == '{"a": 2}'
    assert [item.name for item in path.parent.iterdir()] == ["session.json"]
