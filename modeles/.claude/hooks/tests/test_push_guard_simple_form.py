"""Tests de la forme simple exigée des envois (push_guard.py).

Chercher les envois dangereux un par un ne finit jamais : la revue de sécurité
et la relecture de ses corrections ont trouvé de nouveaux contournements à
chaque tour. Décision : une commande qui envoie
vraiment une branche ou ouvre une PR doit être l'envoi seul, sur une ligne
simple ; tout le reste est refusé. Les textes qui ne font que citer ces mots
(message de commit, texte saisi cité) passent. Chaque forme ci-dessous a été
relevée par une revue ; aucune commande n'est exécutée.
"""

from __future__ import annotations

import time

import pytest
from guard_helpers import OTHER_SESSION, PR_CREATE, SESSION, Workspace, git

NOT_SIMPLE = "ligne simple"


# Contournements relevés par la relecture des corrections de sécurité
# : (commande, outil). Tous visent main, directement ou non.
BYPASSES = [
    ("git push \\\norigin main", "Bash"),
    ("git push `\norigin main", "PowerShell"),
    ("git push # commentaire", "Bash"),
    ("git push # commentaire", "PowerShell"),
    ("cat <<EOF\n$(git push origin main)\nEOF", "Bash"),
    ("git switch main && git push", "Bash"),
    ('git push origin "$(git branch --show-current)"', "Bash"),
    ("for b in main; do git push origin $b; done", "Bash"),
    ("$x += git push origin main", "PowerShell"),
    ("[string]$x = git push origin main", "PowerShell"),
    ("${x} = git push origin main", "PowerShell"),
    ("$a, $b = git push origin main", "PowerShell"),
    ("echo main | xargs -I{} git push origin {}", "Bash"),
    ("winpty git push origin main", "Bash"),
    ("eval git push origin main", "Bash"),
    ("flock /tmp/verrou git push origin main", "Bash"),
    ("setsid git push origin main", "Bash"),
    ("cmd /c git push origin main", "PowerShell"),
    ("find . -maxdepth 0 -exec git push origin main \\;", "Bash"),
    ("git commit -m 'voir <<EOF'\ngit push origin main\nEOF", "Bash"),
    ("git push origin main *>$null", "PowerShell"),
    ("git push origin feat/x *>$null", "PowerShell"),
    # Formes déjà refusées, désormais par la règle de la forme simple.
    ("cd sous-dossier && git push origin main", "Bash"),
    ("timeout 60 git push origin main", "Bash"),
    ("git -c push.default=upstream push", "Bash"),
    ("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=push.default git push", "Bash"),
    ("$out = git push origin main 2>&1; $out", "PowerShell"),
    ("echo `git push origin main`", "Bash"),
    ("if ($?) {git push origin main}", "PowerShell"),
    ("git push origin @{u}:main", "Bash"),
    ("& git push origin main", "PowerShell"),
    ("/usr/bin/git push origin main", "Bash"),
    ("GIT push origin main", "PowerShell"),
    ("git push origin feat/x,main", "PowerShell"),
    ("git push origin {feat/x,main}", "Bash"),
]


@pytest.mark.parametrize(("command", "tool"), BYPASSES)
def test_send_not_in_simple_form_is_denied_in_normal_mode(
    workspace: Workspace, command: str, tool: str
) -> None:
    decision, reason = workspace.command(command, tool=tool)
    assert decision == "deny"
    assert NOT_SIMPLE in reason


@pytest.mark.parametrize(("command", "tool"), BYPASSES)
def test_send_not_in_simple_form_is_denied_in_boost_mode(
    boosted: Workspace, command: str, tool: str
) -> None:
    decision, reason = boosted.command(command, tool=tool)
    assert decision == "deny"
    assert NOT_SIMPLE in reason
    assert "Arrête la chaîne" in reason


def test_unquoted_mention_is_denied_by_prudence(workspace: Workspace) -> None:
    """`git` suivi de `push` compte où qu'il soit dans la commande, pour attraper
    `sudo`, `xargs`, `find -exec`… sans les connaître. Prix accepté : citer un
    envoi sans guillemets est refusé (accepté avant la forme simple)."""
    decision, reason = workspace.command("echo git push origin main")
    assert decision == "deny"
    assert NOT_SIMPLE in reason
    assert workspace.command('echo "git push origin main"') == (None, "")


def test_commented_push_from_main_is_denied(workspace: Workspace) -> None:
    """Un commentaire masquait l'envoi : `git push # …` partait vers main."""
    git(workspace.repo, "checkout", "--quiet", "-b", "main")
    assert workspace.command("git push # commentaire")[0] == "deny"


@pytest.mark.parametrize(
    ("command", "tool"),
    [
        ("sudo -u git gh pr merge 12", "Bash"),
        ('gh api -X PUT "repos/{owner}/{repo}/pulls/12/merge"', "Bash"),
        ('gh api -X PUT "repos/{owner}/{repo}/pulls/12/merge"', "PowerShell"),
        ("gh api repos/o/d/merges -f base=main -f head=feat/x", "Bash"),
        (
            (
                "gh api graphql -f query='mutation { mergePullRequest(input: "
                '{pullRequestId: "x"}) { clientMutationId } }\''
            ),
            "Bash",
        ),
        ("echo 12 | xargs gh pr merge", "Bash"),
    ],
)
def test_merge_in_any_form_is_denied(
    boosted: Workspace, command: str, tool: str
) -> None:
    """Dans les deux modes : la session d'essai est en mode boosté, l'autre non."""
    for session in (SESSION, OTHER_SESSION):
        decision, reason = boosted.command(command, tool=tool, session=session)
        assert decision == "deny"
        assert "Fusion" in reason


def test_second_base_after_a_brace_is_seen_in_boost_mode(boosted: Workspace) -> None:
    """`--body "{x}"` coupait la commande à l'accolade : le second `--base main`
    échappait au contrôle de la base."""
    decision, reason = boosted.command(PR_CREATE + ' --body "{x}" --base main')
    assert decision == "deny"
    assert "base prévue" in reason


def test_pr_body_built_by_substitution_asks_for_a_file(workspace: Workspace) -> None:
    decision, reason = workspace.command(
        "gh pr create --title t --body \"$(cat <<'EOF'\nTexte\nEOF\n)\""
    )
    assert decision == "deny"
    assert "--body-file" in reason


# Travail normal : ni refus ni confirmation, hors mode boosté.
NORMAL_WORK = [
    ("git push -u origin feat/x 2>&1 | tail -3", "Bash"),
    ("git push -u origin feat/x 2>&1 | Select-Object -Last 3", "PowerShell"),
    ("git commit -m \"$(cat <<'EOF'\nexplique git push origin main\nEOF\n)\"", "Bash"),
    ("GIT_TERMINAL_PROMPT=0 git push origin feat/x", "Bash"),
    ("gh pr view 12", "Bash"),
    ("gh pr list", "PowerShell"),
    ("gh pr checks 12", "Bash"),
    ("git -C . --no-pager push origin feat/x", "Bash"),
    ("git merge --ff-only feat/x", "Bash"),
    ("gh pr create --head feat/x --title 'docs: l’envoi' --body-file d.md", "Bash"),
    ('gh pr create --head feat/x --title "fix: corrige #12" --body-file d.md', "Bash"),
    # Défauts des dernières corrections : textes cités pris pour des commandes.
    ("git commit -m 'docs: refuse `gh pr merge 12`'", "Bash"),
    ("git commit -m 'docs: refuse `gh pr merge 12`'", "PowerShell"),
    ("git commit -m 'explique $(git push origin main)'", "Bash"),
    ("git commit -m @'\ndocs: l'envoi par git push origin main\n'@", "PowerShell"),
    ("$m = @'\nl'envoi : git push origin main\n'@\ngit commit -m $m", "PowerShell"),
    ("git -c user.name=x commit -m push", "Bash"),
    ('echo "git push origin main"', "Bash"),
    ("grep -rn 'gh pr merge' docs", "Bash"),
    ("git log --oneline --grep push", "Bash"),
    ("git commit -F - <<'EOF'\nIl n'y a rien\ngit push origin main\nEOF", "Bash"),
    ("ls # l'envoi viendra : git push", "Bash"),
]


@pytest.mark.parametrize(("command", "tool"), NORMAL_WORK)
def test_normal_work_passes(workspace: Workspace, command: str, tool: str) -> None:
    assert workspace.command(command, tool=tool) == (None, "")


# Monitor et le terminal de l'application ne disent pas leur shell : la commande
# est lue par Bash et par PowerShell, et les deux doivent y lire la même chose.
UNKNOWN_SHELL_TOOLS = ["Monitor", "mcp__terminal__run_in_terminal"]


@pytest.mark.parametrize("tool", UNKNOWN_SHELL_TOOLS)
@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin feat/x 2>&1 | tail -3",
        "GIT_TERMINAL_PROMPT=0 git -C . push origin 'feat/x'",
        'gh pr create --head feat/x --title "docs: titre" --body-file d.md',
    ],
)
def test_simple_form_passes_when_the_shell_is_unknown(
    workspace: Workspace, command: str, tool: str
) -> None:
    assert workspace.command(command, tool=tool) == (None, "")


# Travail normal dans son shell (NORMAL_WORK), que l'autre shell lit autrement :
# apostrophe typographique, texte saisi cité, here-string.
READ_DIFFERENTLY = [
    "gh pr create --head feat/x --title 'docs: l’envoi' --body-file d.md",
    "git commit -F - <<'EOF'\nIl n'y a rien\ngit push origin main\nEOF",
    "git commit -m @'\ndocs: l'envoi par git push origin main\n'@",
]


@pytest.mark.parametrize(
    "command",
    [*dict.fromkeys(command for command, _ in BYPASSES), *READ_DIFFERENTLY],
)
def test_doubtful_command_is_denied_when_the_shell_is_unknown(
    workspace: Workspace, command: str
) -> None:
    """Sans shell connu, il suffit qu'un des deux shells lise un envoi hors de la
    forme simple, ou ne sache pas lire la commande, pour qu'elle soit refusée."""
    assert workspace.command(command, tool="Monitor")[0] == "deny"


def test_send_read_differently_by_the_two_shells_is_denied(
    workspace: Workspace,
) -> None:
    """Pour Bash, un envoi de forme simple vers une branche au nom étrange ; pour
    PowerShell, l'apostrophe typographique ferme le texte, et la branche est
    `main`. Sans shell connu, les deux lectures doivent s'accorder."""
    command = "git push origin 'ma’in’'"
    assert workspace.command(command, tool="Bash") == (None, "")
    for tool in UNKNOWN_SHELL_TOOLS:
        decision, reason = workspace.command(command, tool=tool)
        assert decision == "deny"
        assert NOT_SIMPLE in reason


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin boost/essai/a 2>&1 | tail -3",
        "GIT_TERMINAL_PROMPT=0 git push -u origin boost/essai/a",
        "git -C . --no-pager push -u origin boost/essai/a",
        "git push -u origin 'boost/essai/a'",
    ],
)
def test_simple_form_of_a_plan_branch_is_accepted(
    boosted: Workspace, command: str
) -> None:
    assert boosted.command(command) == (None, "")


def test_refusal_names_the_option_without_question_mark(workspace: Workspace) -> None:
    """Le nettoyage des noms remplaçait l'espace du message : « option?-c »."""
    _, reason = workspace.command("git -c remote.origin.push=x push origin feat/x")
    assert "?" not in reason


def test_nested_substitutions_cost_stays_linear(workspace: Workspace) -> None:
    """Chaque `$(…)` imbriqué doublait le temps d'analyse : 60 niveaux ne
    finissaient jamais. Le refus doit tomber en moins d'une seconde."""
    command = "echo " + "$(" * 60 + "git push origin main" + ")" * 60
    start = time.perf_counter()
    decision, _ = workspace.command(command)
    assert decision == "deny"
    assert time.perf_counter() - start < 1
