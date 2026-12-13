"""Tests des interrupteurs et des valeurs de `.claude/kit.toml` lus par les hooks.

Un cas par interrupteur : le contrôle agit sans kit.toml (conftest.py règle
KIT_TOML sur un fichier absent), et se tait une fois coupé avec sa ligne de
risque. Le garde des envois, lui, ne se coupe jamais. Les valeurs du dépôt
(préfixe, dossiers du code, seuils) remplacent celles du kit.
"""

from __future__ import annotations

import io
import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import conversation_guard as cg
import hook_support as hs
import pr_followup
import pr_followup_guard as fg
import project_guard
import push_guard_plan
import pytest
import skill_reminder
import stack_guard as sg
import turn_guard as tg
import welcome
from guard_helpers import SESSION, Workspace, git
from test_turn_guard import BOTTOM, TOP, Conversation, reason
from test_turn_guard_report import ORDER

VALID = """\
[kit]
schema = 1
commit = "0123456789abcdef0123456789abcdef01234567"
date_import = "01/01/2026"

[projet]
nom = "essai"
"""

Cut = Callable[..., None]
Settings = Callable[[str], None]


@pytest.fixture
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Écrit un kit.toml fabriqué et le désigne par KIT_TOML."""

    def write(text: str) -> None:
        path = tmp_path / "kit-essai.toml"
        path.write_text(text, encoding="utf-8")
        monkeypatch.setenv("KIT_TOML", str(path))
        assert hs.load_kit_settings().errors == ()

    return write


@pytest.fixture
def cut(settings: Settings) -> Cut:
    """Coupe ces contrôles, chacun avec sa ligne de risque."""

    def apply(*names: str) -> None:
        lines = "".join(
            f'{name} = false\nrisque_{name} = "risque d\'essai"\n' for name in names
        )
        settings(VALID + "[controles]\n" + lines)
        assert not any(hs.control_enabled(name) for name in names)

    return apply


# --- Démarrage : stack_guard.py, project_guard.py --------------------------------------


def test_verification_version_cut_silences_stack_guard(
    cut: Cut, monkeypatch: pytest.MonkeyPatch, workspace: Workspace
) -> None:
    looked: list[Path] = []

    def root(directory: Path) -> None:
        looked.append(directory)  # puis « hors d'un dépôt » : rien d'autre

    monkeypatch.setattr(sg, "repository_root", root)
    payload = json.dumps({"cwd": str(workspace.repo)})
    sg.run(io.StringIO(payload), io.StringIO())
    assert looked == [workspace.repo]
    cut("verification_version")
    out = io.StringIO()
    sg.run(io.StringIO(payload), out)
    assert (looked, out.getvalue()) == ([workspace.repo], "")


def test_nouveautes_bienvenue_cut_gives_no_digest(
    cut: Cut, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    asked: list[str] = []

    def top(report: str) -> None:
        asked.append(report)  # puis « pile à plusieurs hauts » : pas de résumé

    monkeypatch.setattr(sg, "top_branch", top)
    result = sg.Check(sg.Verdict.ON_TOP, "rapport")
    output: dict[str, Any] = {"systemMessage": "pile"}
    sg.add_welcome_digest(output, tmp_path, result)
    assert asked == ["rapport"]
    cut("nouveautes_bienvenue")
    sg.add_welcome_digest(output, tmp_path, result)
    assert (asked, output) == (["rapport"], {"systemMessage": "pile"})


def test_dossier_du_projet_cut_silences_project_guard(
    cut: Cut, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    checked: list[Path] = []

    def check(cwd: Path, project_dir: Path) -> None:
        checked.append(cwd)

    monkeypatch.setattr(project_guard, "check", check)
    payload = json.dumps({"cwd": str(tmp_path)})
    environ = {"CLAUDE_PROJECT_DIR": str(tmp_path / "autre")}
    project_guard.run(io.StringIO(payload), io.StringIO(), environ)
    assert checked == [tmp_path]
    cut("dossier_du_projet")
    out = io.StringIO()
    project_guard.run(io.StringIO(payload), out, environ)
    assert (checked, out.getvalue()) == ([tmp_path], "")


# --- Chaque message : conversation_guard.py ---------------------------------------------


def run_conversation_guard(tmp_path: Path, marker: Path | None = None) -> str:
    out = io.StringIO()
    payload = json.dumps({"session_id": SESSION})
    cg.run(io.StringIO(payload), out, tmp_path / "etat", {}, count_marker=marker)
    return out.getvalue()


def test_une_conversation_par_sujet_cut_silences_branch_and_context(
    cut: Cut, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(cg, "check_branch", lambda *_: "la branche active a changé")
    monkeypatch.setattr(
        cg, "check_context", lambda *_: "le contexte a franchi un palier"
    )
    shown = run_conversation_guard(tmp_path)
    assert "la branche active a changé" in shown
    assert "le contexte a franchi un palier" in shown
    cut("une_conversation_par_sujet")
    assert run_conversation_guard(tmp_path / "coupe") == ""


def test_rappel_comptage_cut_silences_the_count_reminder(
    cut: Cut, tmp_path: Path
) -> None:
    never_counted = tmp_path / "jamais" / "dernier-comptage.json"
    assert "jamais été comptés" in run_conversation_guard(tmp_path, never_counted)
    cut("rappel_comptage")
    assert run_conversation_guard(tmp_path / "coupe", never_counted) == ""


def test_context_threshold_comes_from_kit_toml_and_the_variable_wins(
    settings: Settings,
) -> None:
    assert cg.read_threshold({}) == 200_000
    settings(VALID + "[seuils]\ncontexte_jetons = 300000\n")
    assert cg.read_threshold({}) == 300_000
    assert cg.read_threshold({"PROJET_CONTEXT_THRESHOLD": "abc"}) == 300_000
    assert cg.read_threshold({"PROJET_CONTEXT_THRESHOLD": "50000"}) == 50_000


def test_count_age_comes_from_kit_toml(settings: Settings, tmp_path: Path) -> None:
    marker = tmp_path / "dernier-comptage.json"
    counted = datetime(2026, 1, 1, tzinfo=UTC)
    marker.write_text(json.dumps({"counted_at": counted.isoformat()}), encoding="utf-8")
    ten_days_later = counted + timedelta(days=10)
    assert cg.due_count_reminder(marker, ten_days_later) is not None
    settings(VALID + "[seuils]\ncomptage_jours = 14\n")
    assert cg.count_max_age() == timedelta(days=14)
    assert cg.due_count_reminder(marker, ten_days_later) is None


# --- Après un outil : skill_reminder.py, pr_followup_guard.py ---------------------------


def edit(workspace: Workspace, name: str, state_dir: Path) -> str:
    payload = {
        "session_id": SESSION,
        "hook_event_name": "PostToolUse",
        "cwd": str(workspace.repo),
        "tool_name": "Edit",
        "tool_input": {"file_path": str(workspace.repo / name)},
    }
    out = io.StringIO()
    skill_reminder.run(io.StringIO(json.dumps(payload)), out, state_dir)
    return out.getvalue()


def test_rappel_skill_cut_silences_skill_reminder(
    cut: Cut, workspace: Workspace, tmp_path: Path
) -> None:
    assert "modeliser-les-donnees" in edit(
        workspace, "backend/models.py", tmp_path / "a"
    )
    cut("rappel_skill")
    assert edit(workspace, "backend/models.py", tmp_path / "b") == ""


def test_code_folders_come_from_kit_toml(
    settings: Settings, workspace: Workspace, tmp_path: Path
) -> None:
    settings(
        VALID.replace(
            'nom = "essai"', 'nom = "essai"\ndossiers_code = ["services/api"]'
        )
    )
    assert "modeliser-les-donnees" in edit(
        workspace, "services/api/models.py", tmp_path / "a"
    )
    assert "ecrire-des-tests" in edit(
        workspace, "services/api/tests/test_x.py", tmp_path / "b"
    )
    assert edit(workspace, "backend/models.py", tmp_path / "c") == ""
    # Le dossier doit être à la racine du dépôt, comme pour « backend ».
    assert edit(workspace, "autre/services/api/models.py", tmp_path / "d") == ""


BRANCH = "feat/suite"
CREATE = f"gh pr create --head {BRANCH} --base feat/base --title titre --body-file d.md"
URL = "https://github.com/exemple/depot/pull/42\n"


@pytest.fixture
def on_branch(workspace: Workspace, monkeypatch: pytest.MonkeyPatch) -> Workspace:
    """Le dépôt fictif sur la branche de la PR ; GitHub décrit une PR ordinaire."""
    git(workspace.repo, "switch", "--quiet", "-c", BRANCH)
    view = {"labels": [], "body": "", "baseRefName": "feat/base"}
    monkeypatch.setattr(pr_followup, "pr_view", lambda *_: view)
    return workspace


def opened(workspace: Workspace) -> str:
    payload = {
        "session_id": SESSION,
        "hook_event_name": "PostToolUse",
        "cwd": str(workspace.repo),
        "tool_name": "Bash",
        "tool_input": {"command": CREATE},
        "tool_response": {"stdout": URL, "stderr": "", "interrupted": False},
    }
    out = io.StringIO()
    fg.run(io.StringIO(json.dumps(payload)), out, workspace.followups)
    return out.getvalue()


def test_suite_pr_cut_gives_no_reminder_after_the_opening(
    cut: Cut, on_branch: Workspace
) -> None:
    cut("suite_pr")
    assert opened(on_branch) == ""
    assert not on_branch.followups.exists()


def test_suite_pr_reminds_without_kit_toml(on_branch: Workspace) -> None:
    assert "PR #42 ouverte" in opened(on_branch)


def test_suite_pr_cut_no_longer_refuses_the_second_push(
    cut: Cut, on_branch: Workspace
) -> None:
    opened(on_branch)
    decision, _ = on_branch.command(f"git push origin {BRANCH}")
    assert decision == "deny"
    cut("suite_pr")
    assert on_branch.command(f"git push origin {BRANCH}") == (None, "")


# --- Mode boosté : push_guard.py ---------------------------------------------------------


def test_mode_booste_cut_makes_the_phrases_ineffective(
    cut: Cut, workspace: Workspace
) -> None:
    workspace.write_plan()
    cut("mode_booste")
    assert workspace.message("mode boosté : go essai") is None
    assert workspace.message("mode boosté : stop") is None


def test_mode_booste_cut_suspends_an_earlier_activation(
    cut: Cut, workspace: Workspace
) -> None:
    # Couper le mode pendant une chaîne validée ne la fait pas juger en mode
    # normal, qui ne refuse pas un envoi hors du plan : elle est suspendue
    # (revue de sécurité de la pile).
    workspace.activate()
    git(workspace.repo, "switch", "--quiet", "-c", "boost/essai/a")
    assert workspace.command("git push origin boost/essai/a")[0] != "ask"
    cut("mode_booste")
    for command in ("git push origin boost/essai/a", "git push origin feat/hors-plan"):
        decision, why = workspace.command(command)
        assert decision == "deny", command
        assert "Mode boosté suspendu" in why
        assert "mode_booste" in why


def test_mode_booste_cut_still_refuses_a_ready_pr_of_a_suspended_chain(
    cut: Cut, workspace: Workspace
) -> None:
    workspace.activate()
    cut("mode_booste")
    decision, why = workspace.command("gh pr edit 7 --remove-label en-preparation")
    assert decision == "deny"
    assert "Mode boosté suspendu" in why


def test_mode_booste_cut_stop_ends_an_earlier_activation(
    cut: Cut, workspace: Workspace
) -> None:
    workspace.activate()
    assert list(workspace.state_dir.glob("*.json"))
    cut("mode_booste")
    shown = workspace.message("mode boosté : stop")
    assert shown is not None and "Mode boosté arrêté" in shown
    assert not list(workspace.state_dir.glob("*.json"))
    # Plus d'état : l'envoi est jugé en mode normal, sans refus du plan.
    assert workspace.command("git push origin feat/hors-plan") == (None, "")
    # Toujours coupé : une nouvelle activation reste sans effet.
    assert workspace.message("mode boosté : go essai") is None


def test_the_push_guard_cannot_be_cut(cut: Cut, workspace: Workspace) -> None:
    cut(*hs.CONTROLS)
    decision, why = workspace.command("git push origin main")
    assert decision == "deny"
    assert "Envoi vers main refusé" in why
    decision, _ = workspace.command("gh pr merge 3")
    assert decision == "deny"


# --- Fin de tour : turn_guard.py -------------------------------------------------------------


def test_format_reponse_cut_skips_the_format_check(cut: Cut, tmp_path: Path) -> None:
    conversation = Conversation(tmp_path)
    conversation.user()
    assert "Format de réponse" in reason(conversation.stop("Une réponse sans modèle."))
    cut("format_reponse")
    assert conversation.stop("Une réponse sans modèle.") is None


def test_rapport_session_cut_skips_the_report_check(cut: Cut, tmp_path: Path) -> None:
    conversation = Conversation(tmp_path)
    conversation.user(ORDER)
    conversation.claude(TOP, tool=True)
    assert tg.REPORT_MISSING in reason(conversation.stop(BOTTOM))
    cut("rapport_session")
    assert conversation.stop(BOTTOM) is None


def test_stop_checks_variable_takes_the_prefix(
    settings: Settings, tmp_path: Path
) -> None:
    conversation = Conversation(tmp_path)
    conversation.user()
    settings(VALID.replace('nom = "essai"', 'nom = "essai"\nprefixe = "mon-depot"'))
    conversation.environ = {"PROJET_STOP_CHECKS": "0"}
    assert conversation.stop("Une réponse sans modèle.") is not None
    conversation.environ = {"MON_DEPOT_STOP_CHECKS": "0"}
    assert conversation.stop("Une réponse sans modèle.") is None


# --- Le préfixe des noms --------------------------------------------------------------------


def test_prefix_renames_every_hook_name(settings: Settings) -> None:
    names = {
        cg.default_state_dir().name: "projet-conversation-guard",
        push_guard_plan.default_state_dir().name: "projet-push-guard",
        pr_followup.default_path().parent.name: "projet-pr-followup",
        skill_reminder.default_state_dir().name: "projet-skill-reminder",
        welcome.state_path().parent.name: "projet-bienvenue",
        sg.archive_driver_name(): "projet-archives",
    }
    assert list(names) == list(names.values())
    settings(VALID.replace('nom = "essai"', 'nom = "essai"\nprefixe = "mon-depot"'))
    assert [
        cg.default_state_dir().name,
        push_guard_plan.default_state_dir().name,
        pr_followup.default_path().parent.name,
        skill_reminder.default_state_dir().name,
        welcome.state_path().parent.name,
        sg.archive_driver_name(),
    ] == [
        "mon-depot-conversation-guard",
        "mon-depot-push-guard",
        "mon-depot-pr-followup",
        "mon-depot-skill-reminder",
        "mon-depot-bienvenue",
        "mon-depot-archives",
    ]
    assert "merge.mon-depot-archives.driver" in sg.archive_driver_warning_text(
        "mon-depot-archives"
    )
    assert "merge.projet-archives" not in sg.archive_driver_warning_text(
        "mon-depot-archives"
    )


def test_count_marker_of_the_hook_takes_the_prefix(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Le repère lu par le rappel du comptage suit le préfixe : count_tokens.py
    l'écrira sous le même nom (branche des scripts)."""
    seen: list[Path | None] = []

    def run(*_: object, count_marker: Path | None = None, **__: object) -> None:
        seen.append(count_marker)

    monkeypatch.setattr(cg, "run", run)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    cg.main()
    settings(VALID.replace('nom = "essai"', 'nom = "essai"\nprefixe = "mon-depot"'))
    cg.main()
    assert seen == [
        tmp_path / ".cache" / "projet-comptage-jetons" / "dernier-comptage.json",
        tmp_path / ".cache" / "mon-depot-comptage-jetons" / "dernier-comptage.json",
    ]


def test_too_nested_kit_toml_cuts_nothing_and_blocks_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, workspace: Workspace
) -> None:
    """Un fichier que tomllib ne peut pas lire (pile dépassée) : fichier
    invalide, valeurs du kit. Ni commande ordinaire refusée, ni contrôle tu."""
    path = tmp_path / "kit-imbrique.toml"
    path.write_text("a = " + "[" * 30_000, encoding="utf-8")
    monkeypatch.setenv("KIT_TOML", str(path))
    assert hs.load_kit_settings().errors == ("fichier trop imbriqué : illisible",)
    assert workspace.command("ls")[0] is None
    assert workspace.command("git push origin main")[0] == "deny"
    assert "modeliser-les-donnees" in edit(
        workspace, "backend/models.py", tmp_path / "a"
    )


def test_invalid_kit_toml_cuts_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, workspace: Workspace
) -> None:
    """Un contrôle coupé sans risque, dans un fichier par ailleurs juste : le
    fichier entier est ignoré, le contrôle agit."""
    path = tmp_path / "kit-invalide.toml"
    path.write_text(VALID + "[controles]\nrappel_skill = false\n", encoding="utf-8")
    monkeypatch.setenv("KIT_TOML", str(path))
    assert "modeliser-les-donnees" in edit(
        workspace, "backend/models.py", tmp_path / "a"
    )
