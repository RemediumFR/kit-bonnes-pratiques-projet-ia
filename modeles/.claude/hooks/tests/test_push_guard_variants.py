"""Tests des écritures voisines d'une commande refusée (push_guard.py).

Constats de gravité faible de la revue de sécurité : une majuscule
(`Merge`), une option abrégée (`--mirr`), une valeur donnée à une option qui n'en
attend pas (`--dry-run=false`). Aucune commande testée n'est exécutée : seule la
décision du hook est lue.
"""

from __future__ import annotations

import pytest
from guard_helpers import OTHER_SESSION, PR_CREATE, SESSION, Workspace

AUTO_MERGE = (
    "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: "
    '{pullRequestId: "x"}) { clientMutationId } }\''
)


def test_merge_written_with_a_capital_is_denied(boosted: Workspace) -> None:
    """`enablePullRequestAutoMerge` active la fusion automatique : seul mot de la
    commande qui la trahit, avec une majuscule."""
    for session in (SESSION, OTHER_SESSION):
        decision, reason = boosted.command(AUTO_MERGE, session=session)
        assert decision == "deny"
        assert "Fusion" in reason


@pytest.mark.parametrize(
    "command",
    [
        "git push --mirr origin",
        "git push --mirro",
        "git push --al origin",
        "git push origin --bran",
        "git push --m origin",
    ],
)
def test_abbreviated_option_that_sends_every_branch_is_denied(
    workspace: Workspace, command: str
) -> None:
    """Git accepte une option abrégée tant qu'elle n'est pas ambiguë : `--mirr`
    vaut `--mirror` (vérifié avec Git 2.56, entre deux dépôts temporaires)."""
    decision, reason = workspace.command(command)
    assert decision == "deny"
    assert "main" in reason


def test_other_options_are_not_taken_for_an_abbreviation(
    workspace: Workspace,
) -> None:
    for command in (
        "git push --atomic origin feat/x",
        "git push --force-with-lease origin feat/x",
        "git push -- origin feat/x",
    ):
        assert workspace.command(command) == (None, "")


def test_dry_run_with_a_value_is_denied_in_boost_mode(boosted: Workspace) -> None:
    """`--dry-run=false` ouvre une vraie PR : lue comme un essai, elle n'était
    pas comptée pour la pause."""
    decision, reason = boosted.command(PR_CREATE + " --dry-run=false")
    assert decision == "deny"
    assert "non admis" in reason
    assert boosted.command(PR_CREATE + " --dry-run") == (None, "")
