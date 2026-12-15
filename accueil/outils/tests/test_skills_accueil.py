"""Forme des descriptions des skills propres à l'accueil (`.claude/skills/`).

Mêmes règles que le test des descriptions des skills des dépôts
(`modeles/.claude/hooks/tests/test_skill_descriptions.py` du kit), que
l'accueil n'a pas : Claude Code charge la description de chaque skill dans
toutes les conversations de l'accueil et s'en sert pour choisir le skill à
ouvrir. Elle dit d'abord quand s'en servir, en 300 caractères au plus. Les
vérifications sont une fonction, appelée aussi sur des textes fabriqués : les
tests de refus restent dans la suite.
"""

from __future__ import annotations

from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / ".claude" / "skills"
START = "À suivre quand "
MAX_LENGTH = 300
SKILL_FILES = sorted(SKILLS.glob("*/SKILL.md"))


def description_errors(name: str, text: str) -> list[str]:
    """Écarts de l'en-tête du skill `name` aux règles ; liste vide si conforme."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return [f"{name} : en-tête absent"]
    if "---" not in lines[1:]:
        return [f"{name} : en-tête non fermé"]
    header = lines[1 : lines.index("---", 1)]
    fields: dict[str, str] = {}
    raw: dict[str, str] = {}
    for line in header:
        key, _, value = line.partition(": ")
        raw[key] = value
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1]
        fields[key] = value
    errors: list[str] = []
    if fields.get("name") != name:
        errors.append(f"{name} : le champ name ne nomme pas le dossier")
    description = fields.get("description", "")
    if not description.startswith(START):
        errors.append(f"{name} : la description ne commence pas par « {START}»")
    if len(description) > MAX_LENGTH:
        errors.append(f"{name} : description de {len(description)} caractères")
    # Un « : » nu couperait la valeur en YAML : il est alors entre guillemets.
    value = raw.get("description", "")
    if not value.startswith('"') and ": " in value:
        errors.append(f"{name} : « : » dans une description sans guillemets")
    return errors


def skill_text(name: str, description: str) -> str:
    return f"---\nname: {name}\ndescription: {description}\n---\n\n# Titre\n"


def test_skills_are_found() -> None:
    """Le skill livré par le kit est vu ; un skill ajouté dans l'accueil aussi."""
    assert "creer-un-depot" in [path.parent.name for path in SKILL_FILES]


@pytest.mark.parametrize("skill_file", SKILL_FILES, ids=lambda path: path.parent.name)
def test_description_says_when_to_use_the_skill(skill_file: Path) -> None:
    text = skill_file.read_text(encoding="utf-8")
    assert description_errors(skill_file.parent.name, text) == []


def test_well_formed_description_passes() -> None:
    text = skill_text("essai", '"À suivre quand on essaie : rien d\'autre."')
    assert description_errors("essai", text) == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("# Sans en-tête\n", "en-tête absent"),
        ("---\nname: essai\n", "en-tête non fermé"),
        (skill_text("autre", '"À suivre quand on essaie."'), "ne nomme pas"),
        (skill_text("essai", '"Sert à essayer."'), "ne commence pas"),
        (skill_text("essai", '"À suivre quand ' + "x" * 300 + '"'), "caractères"),
        (skill_text("essai", "À suivre quand on essaie : rien."), "sans guillemets"),
    ],
    ids=["sans-en-tete", "non-ferme", "nom", "debut", "longueur", "guillemets"],
)
def test_bad_description_is_refused(text: str, expected: str) -> None:
    errors = description_errors("essai", text)
    assert any(expected in error for error in errors), errors
