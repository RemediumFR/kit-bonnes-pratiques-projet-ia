"""Outils communs aux tests des hooks : Git, et pour push_guard.py, dépôt fictif,
plan, appels du hook.

Rien n'est simulé : de vrais dépôts Git temporaires, de vrais plans écrits dans
`docs/plans-boost/`. Aucune commande testée n'est exécutée : seule la décision du
hook est lue.
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import push_guard as pg

SETTINGS = Path(__file__).resolve().parents[2] / "settings.json"
SESSION = "3f2b9c1e-0000-4000-8000-000000000002"
OTHER_SESSION = "3f2b9c1e-0000-4000-8000-000000000003"
SHA = "0123456789abcdef0123456789abcdef01234567"

PLAN = """# Plan du mode boosté : essai

| Ordre | Branche | Base | Ce qu'elle touche | Scénarios de vérification |
|---|---|---|---|---|
| 1 | `boost/essai/a` | `feat/base` | le modèle | un test |
| 2 | `boost/essai/b` | `boost/essai/a` | l'API | deux tests |
"""


def git(repo: Path, *args: str) -> str:
    """Lance Git dans le dépôt de test et rend sa sortie."""
    executable = shutil.which("git")
    assert executable is not None, "Git est nécessaire à ces tests"
    # Arguments fixes écrits dans le test, sans shell : rien d'extérieur ne peut
    # modifier la commande (règle ruff S603 levée pour cette ligne).
    result = subprocess.run(  # noqa: S603
        [
            executable,
            "-C",
            str(repo),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            *args,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def plan_with(count: int) -> str:
    """Un plan de `count` PR empilées."""
    rows = ["| Ordre | Branche | Base |", "|---|---|---|"]
    base = "feat/base"
    for number in range(1, count + 1):
        branch = f"boost/long/pr-{number}"
        rows.append(f"| {number} | `{branch}` | `{base}` |")
        base = branch
    return "\n".join(rows) + "\n"


def init_repository(path: Path) -> None:
    """Un dépôt Git fictif, sur `feat/base`, avec un premier commit."""
    path.mkdir(parents=True)
    git(path, "init", "--quiet", "-b", "feat/base")
    git(path, "commit", "--quiet", "--allow-empty", "-m", "départ")


class Workspace:
    """Un dépôt fictif, son dossier de plans et le dossier d'état du hook.

    `template` : un dépôt déjà créé, copié plutôt que recréé (deux lancements
    de Git de moins par test, sur plus de 300 tests).
    """

    def __init__(self, root: Path, template: Path | None = None) -> None:
        self.repo = root / "depot"
        if template is None:
            init_repository(self.repo)
        else:
            shutil.copytree(template, self.repo)
        self.state_dir = root / "etat"
        # Fichier d'état de la suite des PR (pr_followup.py), dans son dossier.
        self.followups = root / "suites" / "suites-de-pr.json"

    def write_plan(self, text: str = PLAN, name: str = "essai") -> Path:
        path = self.repo / "docs" / "plans-boost" / f"{name}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def call(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        stdout = io.StringIO()
        pg.run(io.StringIO(json.dumps(payload)), stdout, self.state_dir, self.followups)
        output = stdout.getvalue()
        return json.loads(output) if output else None

    def message(self, text: str, session: str = SESSION) -> str | None:
        """Un message de l'utilisateur : le texte affiché par le hook, ou None."""
        output = self.call(
            {
                "session_id": session,
                "hook_event_name": "UserPromptSubmit",
                "cwd": str(self.repo),
                "prompt": text,
            }
        )
        if output is None:
            return None
        context = output["hookSpecificOutput"]["additionalContext"]
        assert output["systemMessage"] in context
        return str(output["systemMessage"])

    def command(
        self,
        command: str,
        tool: str = "Bash",
        session: str = SESSION,
        cwd: Path | None = None,
    ) -> tuple[str | None, str]:
        """Une commande de Claude : (décision, raison) ; (None, "") si rien."""
        return self.tool(tool, {"command": command}, session, cwd)

    def tool(
        self,
        tool: str,
        tool_input: dict[str, Any],
        session: str = SESSION,
        cwd: Path | None = None,
    ) -> tuple[str | None, str]:
        output = self.call(
            {
                "session_id": session,
                "hook_event_name": "PreToolUse",
                "cwd": str(cwd or self.repo),
                "tool_name": tool,
                "tool_input": tool_input,
            }
        )
        if output is None:
            return None, ""
        specific = output["hookSpecificOutput"]
        assert specific["hookEventName"] == "PreToolUse"
        return specific["permissionDecision"], specific["permissionDecisionReason"]

    def activate(self, text: str = PLAN, name: str = "essai") -> None:
        self.write_plan(text, name)
        shown = self.message(f"mode boosté : go {name}")
        assert shown is not None and "activé" in shown, shown


PR_CREATE = (
    "gh pr create --head boost/essai/b --base boost/essai/a "
    '--label "mode boosté" --title "feat: titre" --body-file description.md'
)
