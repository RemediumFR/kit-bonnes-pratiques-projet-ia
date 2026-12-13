"""Rappel de la suite de l'ouverture d'une PR (hook PostToolUse).

Claude Code lance ce script après une commande `gh pr create` ou `gh pr edit`
de Claude (Bash, PowerShell, Monitor, terminal de l'application) et après le
renommage d'une conversation. Il :

- après une ouverture de PR réussie (`gh pr create`), note la PR à suivre et
  rappelle à Claude les étapes de la suite, avec le numéro de la PR ; pour une
  réservation (étiquette `en-preparation`), seulement le renommage ;
- après le passage d'une réservation en « prête à relire »
  (`gh pr edit <n> --remove-label en-preparation`), rappelle la suite complète ;
- après un renommage de la conversation elle-même, le note.

Les commandes sont lues par le même lecteur que push_guard.py (mêmes outils,
mêmes shells, même branche de PR) : ce qui est contrôlé avant l'envoi est ce
qui est suivi après l'ouverture. Le refus du second envoi tant que la suite
n'est pas finie est fait par push_guard.py, avec le même état (pr_followup.py,
qui explique les règles). Décision et limites : docs/outils.md, « Suite de
l'ouverture d'une PR ».

Échec : ce hook ne bloque rien (la commande a déjà eu lieu). En erreur, il
prévient Claude et l'humain que la suite est à faire sans son aide.
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from typing import Any, TextIO

# Les hooks sont lancés avec `python -I` : le dossier du script est ajouté au
# chemin d'import pour trouver les modules voisins (comme push_guard.py).
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Imports placés après l'ajout du dossier au chemin (ruff les accepte après
# `sys.path.insert`).
from hook_support import claim_call, control_enabled, prompt_output, use_utf8_streams
from pr_followup import (
    GUIDE,
    RESERVED_LABEL,
    default_path,
    find,
    labels_of,
    mark_renamed,
    reminder,
    reservation_reminder,
    resolve_tip,
    start,
    unverified,
)
from push_guard_commands import (
    PR_URL,
    SHELL_TOOLS,
    PrCreate,
    PrEdit,
    active_branch,
    command_directory,
    head_of,
    read_command,
    read_pr_edit,
)
from push_guard_shell import Dialect

RENAME_TOOL = "mcp__ccd_session_mgmt__set_session_title"


def _output(message: str) -> dict[str, Any]:
    return prompt_output(message, f"Hook pr_followup_guard : {message}", "PostToolUse")


def _stdout_of(response: object) -> str:
    """Sortie de la commande, telle que l'outil la rend (texte, ou objet avec
    `stdout` ou `output`)."""
    if isinstance(response, str):
        return response
    if isinstance(response, dict):
        for key in ("stdout", "output"):
            value = response.get(key)
            if isinstance(value, str):
                return value
    return ""


def _commit_of(directory: Path | None, branch: str) -> str | None:
    if directory is None:
        return None
    return resolve_tip(directory, f"refs/heads/{branch}")


def on_create(create: PrCreate, stdout: str, followups: Path) -> dict[str, Any] | None:
    """Après `gh pr create` : note la PR et rappelle la suite."""
    if "--dry-run" in create.options:
        return None
    branch = head_of(create)
    found = PR_URL.search(stdout)
    commit = _commit_of(create.directory, branch) if branch else None
    if branch is None or found is None or commit is None:
        return _output(unverified("Une PR vient peut-être d'être ouverte"))
    number = int(found["number"])
    reserved = RESERVED_LABEL in labels_of(create.options.get("--label", []))
    start(followups, branch, number, reserved=reserved, base=commit)
    if reserved:
        return _output(reservation_reminder(number, branch))
    return _output(reminder(number, branch))


def on_edit(
    edit: PrEdit, directory: Path | None, followups: Path
) -> dict[str, Any] | None:
    """Après `gh pr edit` : au passage en « prête à relire », la suite complète."""
    if RESERVED_LABEL not in labels_of(edit.removed_labels):
        return None
    number = edit.number
    branch = find(followups, number) if number is not None else None
    if branch is None:
        # Réservation faite dans une autre conversation dont l'état manque :
        # la branche est celle du dossier de la commande.
        branch = active_branch(directory)
    commit = _commit_of(directory, branch) if branch else None
    if number is None or branch is None or commit is None:
        return _output(
            unverified("La PR vient peut-être de passer en « prête à relire »")
        )
    start(followups, branch, number, reserved=False, base=commit)
    return _output(reminder(number, branch))


def on_shell(
    command: str,
    dialects: tuple[Dialect, ...],
    stdout: str,
    directory: Path | None,
    followups: Path,
) -> dict[str, Any] | None:
    """Un `gh pr create` (lu comme push_guard.py le lit : la forme simple,
    seule admise) ou un `gh pr edit`."""
    edit = read_pr_edit(command, dialects)
    if edit is not None:
        return on_edit(edit, directory, followups)
    action = read_command(command, dialects, directory)
    if isinstance(action, PrCreate):
        return on_create(action, stdout, followups)
    return None


def on_rename(tool_input: dict[str, Any], followups: Path) -> None:
    """Renommage de la conversation elle-même : noté pour les PR qu'il nomme."""
    title = tool_input.get("title")
    if tool_input.get("session_id") == "self" and isinstance(title, str):
        mark_renamed(followups, title)


def run(stdin: TextIO, stdout: TextIO, followups: Path) -> None:
    """Lit l'entrée du hook et écrit le rappel éventuel.

    `followups` : fichier d'état de la suite des PR (pr_followup.py).
    """
    if not control_enabled("suite_pr"):
        return  # coupé par le dépôt (kit.toml) : ni rappel, ni suite notée
    payload = json.load(stdin)
    if not isinstance(payload, dict) or payload.get("hook_event_name") != "PostToolUse":
        return
    # Second lancement pour la même commande (`pr create`, `pr edit`… dans une
    # même commande composée) : le premier rappelle et écrit seul (hook_support).
    if not claim_call(followups.parent / "appels", "pr_followup", payload):
        return
    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_name, str) or not isinstance(tool_input, dict):
        return
    output: dict[str, Any] | None = None
    if tool_name == RENAME_TOOL:
        on_rename(tool_input, followups)
    elif tool_name in SHELL_TOOLS:
        command = tool_input.get("command")
        cwd = payload.get("cwd")
        if isinstance(command, str) and isinstance(cwd, str) and cwd:
            output = on_shell(
                command,
                SHELL_TOOLS[tool_name],
                _stdout_of(payload.get("tool_response")),
                command_directory(tool_name, tool_input, Path(cwd)),
                followups,
            )
    if output is not None:
        json.dump(output, stdout, ensure_ascii=False)


def main() -> int:
    """Point d'entrée. En erreur : prévenir, sans bloquer (rien à bloquer)."""
    use_utf8_streams()
    raw = sys.stdin.read()
    try:
        run(io.StringIO(raw), sys.stdout, default_path())
    except Exception as error:  # noqa: BLE001
        # Le hook ne doit jamais se taire en panne : sinon la suite de la PR ne
        # serait ni rappelée ni vérifiée, sans que personne le sache (règle
        # ruff BLE001, « exception trop large », levée pour cette raison).
        message = (
            f"Hook de la suite des PR en erreur ({type(error).__name__}). Si une "
            "PR vient d'être ouverte ou de passer en « prête à relire », fais la "
            f"suite à la main ({GUIDE}) et préviens l'utilisateur."
        )
        json.dump(_output(message), sys.stdout, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
