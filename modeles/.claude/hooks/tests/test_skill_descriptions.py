"""Forme des descriptions des skills du dépôt (frontmatter `description`).

Claude Code charge la description de chaque skill dans toutes les conversations
et s'en sert pour choisir le skill à ouvrir. Décision du projet d'origine, après
un audit des jetons : elle dit d'abord quand s'en servir, en 300 caractères au
plus. Rangé avec les tests des hooks, que la CI lance déjà ; ce test ne dépend
d'aucun hook.
"""

from __future__ import annotations

from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
START = "À suivre quand "
MAX_LENGTH = 300
# Les six skills du tronc commun : présents quels que soient les modules gardés.
MIN_SKILLS = 6


def frontmatter(skill_file: Path) -> dict[str, str]:
    """Champs `clé: valeur` de l'en-tête du skill, guillemets retirés."""
    lines = skill_file.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "---", f"{skill_file} : en-tête absent"
    fields: dict[str, str] = {}
    for line in lines[1:]:
        if line == "---":
            return fields
        key, _, value = line.partition(": ")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1]
        fields[key] = value
    raise AssertionError(f"{skill_file} : en-tête non fermé")


SKILL_FILES = sorted(SKILLS.glob("*/SKILL.md"))


def test_skills_are_found() -> None:
    assert len(SKILL_FILES) >= MIN_SKILLS


@pytest.mark.parametrize("skill_file", SKILL_FILES, ids=lambda path: path.parent.name)
def test_description_says_when_to_use_the_skill(skill_file: Path) -> None:
    fields = frontmatter(skill_file)
    assert fields.get("name") == skill_file.parent.name
    description = fields.get("description", "")
    assert description.startswith(START), description[:60]
    assert len(description) <= MAX_LENGTH, len(description)
    # Un « : » nu couperait la valeur en YAML : il est alors entre guillemets.
    raw = skill_file.read_text(encoding="utf-8").splitlines()
    line = next(line for line in raw if line.startswith("description: "))
    value = line.removeprefix("description: ")
    assert value.startswith('"') or ": " not in value
