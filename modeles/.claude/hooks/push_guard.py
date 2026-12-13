"""Garde-fou des envois de Claude et mode boosté (hooks PreToolUse et UserPromptSubmit).

Le mode boosté (skill `travailler-en-mode-booste`, module à l'essai) laisse Claude envoyer les branches et ouvrir les PR d'un plan validé, sans
redemander d'accord à chaque PR. `CLAUDE.md` préfère un contrôle automatique à une
phrase : ce script en est un. Claude Code le lance dans deux cas.

Avant chaque commande `git` ou `gh` de Claude (PreToolUse), il décide :

- dans tous les cas, refus d'un envoi vers `main` et de toute fusion de PR
  (`gh pr merge`, fusion automatique) : interdits de `CLAUDE.md` ; refus aussi
  d'un envoi de la branche active quand le script ne sait pas la lire, car elle
  est peut-être `main` ;
- hors mode boosté, rien d'autre n'est décidé ici : l'envoi reste soumis à
  l'accord de l'utilisateur (règle de `CLAUDE.md`), sauf vers une branche
  `boost/`, réservée au mode boosté, pour laquelle Claude Code demande une
  confirmation à l'utilisateur ;
- en mode boosté, seuls passent l'envoi d'une branche du plan et l'ouverture de
  sa PR, sous une forme stricte, et une confirmation est redemandée toutes les
  N PR publiées (la pause du plan, 5 par défaut, push_guard_plan.py). Réservation de la chaîne : une PR
  du plan ouverte avec l'étiquette `en-preparation` ne compte pas à son
  ouverture, mais à son passage en « prête à relire » (`gh pr edit <n>
  --remove-label en-preparation`).

À chaque message (UserPromptSubmit), il active le mode boosté pour la
conversation quand le message entier est `mode boosté : go <nom>` et que le plan
`docs/plans-boost/<nom>.md` est lisible ; `mode boosté : stop` l'arrête. Les
rappels que l'application ajoute en tête du message sont ignorés. Le texte
du message n'est comparé qu'à ces deux phrases : rien n'en est gardé. L'état
retenu (plan, empreinte SHA-256 du fichier, PR ouvertes) est un petit fichier par
conversation, dans un dossier propre à l'utilisateur
(`~/.cache/projet-push-guard/`). Un plan modifié après sa validation
suspend le mode boosté : il faut le revalider.

Forme simple : une commande qui envoie vraiment une branche ou ouvre
une PR doit être l'envoi seul, sur une ligne simple (push_guard_shell.py) ;
sinon, refus dans tous les modes. Le garde-fou ne cherche plus les envois
dangereux un par un : chaque revue en trouvait de nouveaux.

Suite de l'ouverture d'une PR : dans tous les modes, l'envoi d'une
branche dont la PR a été ouverte est refusé tant que la suite (renommage,
archive, jetons, docs/bienvenue.md) n'est ni faite ni inscrite dans la
description de la PR (pr_followup.py, pr_followup_guard.py).

Ce hook protège des erreurs de Claude, pas d'un contournement volontaire (alias
Git, commande indirecte comme `bash -c "…"`, écriture du fichier d'état), ni des
commandes lancées par l'utilisateur lui-même. Décision et limites :
docs/outils.md, « Mode boosté ».

Échec : la commande de `.claude/settings.json` porte `"onFailure": "block"` pour
PreToolUse (un garde-fou en panne bloque la commande plutôt que de la laisser
passer) ; pour UserPromptSubmit, elle finit par `|| exit 1` (un message n'est
jamais bloqué, comme pour conversation_guard.py).
"""

from __future__ import annotations

import io
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TextIO

# Les hooks sont lancés avec `python -I`, qui n'ajoute pas le dossier du script au
# chemin d'import : il est ajouté ici, pour trouver les modules voisins,
# versionnés avec ce script (aucune variable d'environnement n'est lue).
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Imports placés après l'ajout du dossier au chemin : seule façon de trouver les
# modules voisins sous `python -I` (ruff les accepte après `sys.path.insert`).
from hook_support import (
    REMOTE,
    claim_call,
    control_enabled,
    prompt_output,
    repository_root,
    safe_name,
    state_path,
    use_utf8_streams,
)
from pr_followup import RESERVED_LABEL, check_followup, finish, labels_of
from pr_followup import default_path as default_followup_path
from pr_followup import find as find_followup
from push_guard_commands import (
    SHELL_TOOLS,
    PrCreate,
    PrEdit,
    Push,
    Reading,
    command_directory,
    destinations,
    head_of,
    push_target,
    read_command,
    read_pr_edit,
    sources,
)
from push_guard_plan import (
    BOOST_PREFIX,
    PLAN_DIR,
    PLAN_NAME,
    Plan,
    PlanError,
    State,
    default_state_dir,
    load_state,
    read_plan,
    save_state,
)
from push_guard_shell import Dialect

MAIN_BRANCH = "main"


# Étiquette et phrases du mode boosté : valeurs du kit, communes à tous les
# dépôts (les tests et les skills les écrivent en dur), jamais réglées par
# kit.toml. Un dépôt peut seulement rendre les phrases sans effet
# (`controles.mode_booste = false`).
LABEL = "mode boosté"


# Phrases d'activation et d'arrêt : le message entier, et rien d'autre (seuls
# les rappels de l'application placés en tête sont retirés avant).
# Un message qui la cite au milieu d'un texte (consigne recopiée, rapport d'une
# autre session) n'active rien. Majuscules et accent tolérés sur « mode boosté ».
ACTIVATE = re.compile(
    rf"(?i:mode\s+boost[ée]\s*:\s*go)\s+(?P<plan>{PLAN_NAME.pattern})"
)


STOP = re.compile(r"(?i:mode\s+boost[ée]\s*:\s*stop)")


# Rappels que l'application ajoute en tête de certains messages : retirés avant
# la comparaison (without_leading_reminders).
REMINDER_OPEN = "<system-reminder>"
REMINDER_CLOSE = "</system-reminder>"
SPACES = re.compile(r"\s*")


# Mots qui font lire la commande (les mêmes que les filtres `if` du réglage).
# `Merge` aussi : `gh api graphql` active la fusion automatique par la mutation
# `enablePullRequestAutoMerge` (revue de sécurité).
# L'étiquette de réservation aussi : son retrait compte pour la pause du mode
# boosté, et `gh issue edit` ou `gh api` peuvent le faire (revue de sécurité).
TRIGGER = re.compile(r"push|[Mm]erge|\bpr\b|(?i:en-preparation)")


AUTO_MERGE_TOOL = "mcp__ccd_pr__set_auto_merge"


# Envois qui visent toutes les branches, `main` comprise.
PUSH_ALL = frozenset({"--all", "--branches", "--mirror"})


def sends_every_branch(option: str) -> bool:
    """`--all`, `--branches`, `--mirror`, ou leur début : Git accepte une option
    abrégée (`--mirr`). Une abréviation ambiguë (`--a`), que Git refuse, compte
    aussi."""
    return len(option) > 2 and any(name.startswith(option) for name in PUSH_ALL)


# Mode boosté : seules options admises sur `git push`.
BOOST_PUSH_FLAGS = frozenset(
    {"-u", "--set-upstream", "-n", "--dry-run", "-q", "--quiet", "-v", "--verbose"}
)


BOOST_PUSH_FORM = "git push [-u] origin <branche du plan>"


GH_CREATE_BOOST_OPTIONS = frozenset(
    {
        "--base",
        "--head",
        "--label",
        "--title",
        "--body",
        "--body-file",
        "--reviewer",
        "--assignee",
        "--dry-run",
    }
)


BOOST_PR_FORM = (
    f'gh pr create --head <branche du plan> --base <sa base> --label "{LABEL}" '
    "--title <titre> --body-file <fichier>"
)


STOP_CHAIN = "Arrête la chaîne du mode boosté et préviens l'utilisateur."


NOT_SIMPLE = (
    "Envoi ou ouverture de PR refusé : lance l'envoi seul, sur une ligne simple. "
    "Forme exigée : `git push …` ou `gh pr create …` en tête de la commande, "
    "seules options globales `-C <dossier>` et `--no-pager`, sans `&&`, `;`, "
    "`$(…)`, apostrophe inverse, variable, commentaire, enveloppe (`sudo`, "
    "`xargs`…) ni retour à la ligne ; seuls `2>&1` et un filtre `| tail -N` "
    "peuvent suivre. Description de PR : `--body-file <fichier>`."
)


UNREADABLE = (
    "Commande illisible pour le garde-fou des envois (guillemets ou texte saisi "
    "non fermés) : lance l'envoi seul, sur une ligne simple."
)


# La destination dépend de la branche active, que le garde-fou ne sait pas lire
# (revue de sécurité : il concluait « pas main » et laissait passer).
UNREADABLE_BRANCH = (
    "Envoi refusé : il vise la branche active, que le garde-fou ne sait pas lire "
    "(dossier inconnu de lui ou introuvable, hors d'un dépôt, hors d'une branche, "
    "ou terminal de l'application sans `cwd` en chemin complet). Nomme la branche "
    "envoyée : `git push origin <branche>`."
)


UNREADABLE_HEAD = (
    "Cette PR est celle de la branche active, que le garde-fou ne sait pas lire : "
    "elle est peut-être réservée au mode boosté, donc son ouverture demande la "
    "confirmation de l'utilisateur. Pour l'éviter : `--head <branche>`."
)


MERGE_REFUSAL = (
    "Fusion de PR refusée (CLAUDE.md, « Interdits ») : la fusion se fait sur "
    "GitHub, par un humain, après la relecture."
)


GUIDE = "skill travailler-en-mode-booste"


@dataclass
class Decision:
    """Décision sur un appel d'outil : refus, confirmation demandée, ou rien.

    `pr_to_count` : en mode boosté, la branche de la PR que la commande ouvre
    pour la première fois, à compter pour la pause si rien ne la refuse.
    `followups_done` : branches dont la suite de l'ouverture de la PR est finie,
    à retirer de l'état si rien ne refuse l'envoi (pr_followup.py).
    """

    deny: list[str] = field(default_factory=list)
    ask: list[str] = field(default_factory=list)
    pr_to_count: str | None = None
    followups_done: list[str] = field(default_factory=list)

    def merge(self, other: Decision) -> None:
        self.deny.extend(other.deny)
        self.ask.extend(other.ask)
        self.pr_to_count = self.pr_to_count or other.pr_to_count
        self.followups_done.extend(other.followups_done)


# --- Les trois cas du mode ----------------------------------------------------------


@dataclass(frozen=True)
class Normal:
    """Hors mode boosté : l'envoi reste soumis à l'accord de l'utilisateur."""


@dataclass(frozen=True)
class Boosted:
    """Mode boosté actif : le plan validé, inchangé depuis sa validation."""

    plan: Plan
    state: State


@dataclass(frozen=True)
class Suspended:
    """Mode boosté validé, mais le plan ne vaut plus (absent, modifié…)."""

    reason: str


Mode = Normal | Boosted | Suspended

# Raison de la suspension quand `.claude/kit.toml` coupe le mode boosté pendant
# une chaîne : « mode boosté : go » est alors sans effet, seul l'arrêt la clôt.
BOOST_CUT = (
    "« mode_booste » coupé par .claude/kit.toml pendant une chaîne validée ; "
    "tant qu'il est coupé, seul « mode boosté : stop » la clôt"
)


def mode_of(state: State | None) -> Mode:
    """Le mode de la conversation, d'après son état et le plan relu."""
    if state is None:
        return Normal()
    if not control_enabled("mode_booste"):
        # Mode boosté coupé par le dépôt pendant une chaîne validée : l'état
        # n'est pas ignoré, car le mode normal ne refuse pas un envoi hors du
        # plan (revue de sécurité de la pile). La chaîne est suspendue jusqu'à
        # « mode boosté : stop », lu même quand le mode est coupé (on_prompt).
        return Suspended(BOOST_CUT)
    try:
        plan = read_plan(Path(state.path), state.plan)
    except PlanError as error:
        return Suspended(str(error))
    if plan.digest != state.digest:
        return Suspended("plan modifié depuis sa validation")
    return Boosted(plan, state)


# --- Règles -------------------------------------------------------------------------


def check_push_always(
    push: Push, targets: list[str | None], state: State | None
) -> Decision:
    """Ce qui est refusé dans tous les modes : un envoi qui atteint `main`, ou
    qui vise la branche active quand elle est illisible.

    `targets` : les branches visées (`destinations`), calculées une fois.
    """
    reaches_main = (
        any(sends_every_branch(name) for name, _ in push.options)
        # `:` et `+:` envoient toutes les branches de même nom, main comprise.
        or any(refspec.lstrip("+") == ":" for refspec in push.refspecs)
        or any("*" in refspec for refspec in push.refspecs)
        or MAIN_BRANCH in targets
        # Sans branche nommée, la branche suivie peut être main (réglage
        # `push.default=upstream`, piège du skill completer-une-pr-empilee).
        or (
            not push.refspecs
            and (push_target(push.directory) or "").endswith(f"/{MAIN_BRANCH}")
        )
    )
    if not reaches_main:
        if None in targets:
            return Decision(deny=[_stopping(UNREADABLE_BRANCH, state)])
        return Decision()
    refusal = (
        f"Envoi vers {MAIN_BRANCH} refusé (CLAUDE.md, « Interdits ») : toute "
        "fusion dans main passe par une pull request relue. Ne cherche pas à "
        "contourner ce refus ; préviens l'utilisateur."
    )
    return Decision(deny=[refusal])


def check_push_followup(
    push: Push, targets: list[str | None], followups: Path, state: State | None
) -> Decision:
    """Dans tous les modes : refus de l'envoi d'une branche dont la suite de
    l'ouverture de la PR n'est pas finie (pr_followup.py). Une suite finie est
    notée dans la décision, pour être retirée de l'état par `run`. Chaque
    branche est jugée sur le commit envoyé vers elle (`sources`)."""
    decision = Decision()
    for target, source in zip(targets, sources(push), strict=True):
        if target is None:
            continue  # branche illisible : déjà refusée par check_push_always
        verdict = check_followup(followups, target, push.directory, source)
        if verdict.refusal is not None:
            decision.deny.append(_stopping(verdict.refusal, state))
        if verdict.finished:
            decision.followups_done.append(target)
    return decision


def check_boost_branch_in_normal_mode(
    branches: list[str | None], action: str
) -> Decision:
    """Hors mode boosté : une branche `boost/` demande la confirmation, pour
    l'envoi comme pour l'ouverture de sa PR (`action`)."""
    return Decision(
        ask=[
            f"La branche « {safe_name(branch)} » est réservée au mode boosté, qui "
            f"n'est pas actif dans cette conversation : {action} demande la "
            "confirmation de l'utilisateur."
            for branch in branches
            if branch is not None and branch.startswith(BOOST_PREFIX)
        ]
    )


def check_push_boost(push: Push, plan: Plan) -> Decision:
    """En mode boosté : une seule branche du plan, sous la forme stricte."""
    problems: list[str] = []
    if push.remote != REMOTE or any(name == "--repo" for name, _ in push.options):
        problems.append(f"le dépôt visé doit être {REMOTE}")
    if len(push.refspecs) != 1:
        problems.append("une seule branche, nommée explicitement")
    branch = push.refspecs[0] if len(push.refspecs) == 1 else None
    if branch is not None and plan.base_of(branch) is None:
        problems.append(
            f"« {safe_name(branch)} » n'est pas une branche du plan « {plan.name} »"
        )
    for name, value in push.options:
        if name.startswith("--force"):
            # Décidé (docs/guide-git.md, « PR empilées ») : une
            # branche envoyée ne se réécrit plus, on y intègre sa base par une
            # fusion. En mode boosté, aucun envoi forcé n'a donc de raison
            # d'être, même sécurisé (`--force-with-lease`, `--force-if-includes`).
            problems.append(
                f"{safe_name(name)} non admise : une branche envoyée ne se réécrit "
                "plus, on y intègre sa base par une fusion (git merge), puis envoi "
                "normal"
            )
        elif name in BOOST_PUSH_FLAGS:
            continue  # `-uq` arrive ici déjà séparé en `-u` et `-q`
        else:
            problems.append(f"option {safe_name(name)} non admise en mode boosté")
    decision = Decision()
    if problems:
        decision.deny.append(
            "Envoi refusé en mode boosté : " + " ; ".join(problems) + ". Forme "
            f"admise : {BOOST_PUSH_FORM}. {STOP_CHAIN}"
        )
    return decision


def check_pr_create_boost(create: PrCreate, plan: Plan, counted: list[str]) -> Decision:
    """En mode boosté : PR du plan, base prévue, étiquette, et la pause.

    `counted` : les PR déjà autorisées depuis la validation. Une ouverture
    acceptée nomme la PR à compter (`pr_to_count`).
    """
    problems: list[str] = []
    heads = create.options.get("--head", [])
    head = heads[-1] if len(heads) == 1 else None
    base = plan.base_of(head) if head else None
    if head is None:
        problems.append("--head doit nommer la branche, une seule fois")
    elif base is None:
        problems.append(
            f"« {safe_name(head)} » n'est pas une branche du plan « {plan.name} »"
        )
    bases = create.options.get("--base", [])
    if base is not None and bases != [base]:
        problems.append(f"--base doit être la base prévue au plan, « {base} »")
    labels = [
        unicodedata.normalize("NFC", label)
        for label in create.options.get("--label", [])
    ]
    if LABEL not in labels:
        problems.append(f"l'étiquette « {LABEL} » est obligatoire (--label)")
    unexpected = [
        name for name in create.options if name not in GH_CREATE_BOOST_OPTIONS
    ]
    unexpected += create.others
    if unexpected:
        shown = ", ".join(safe_name(name) for name in unexpected)
        problems.append(f"arguments non admis en mode boosté : {shown}")
    if problems:
        refusal = (
            "Ouverture de PR refusée en mode boosté : "
            + " ; ".join(problems)
            + f". Forme admise : {BOOST_PR_FORM}. {STOP_CHAIN}"
        )
        return Decision(deny=[refusal])
    # Réservation de la chaîne (décision du projet d'origine) : toutes
    # les PR du plan s'ouvrent « en préparation » dès la validation. Elles ne
    # comptent pas ici : la pause se compte à leur passage en « prête à
    # relire » (check_pr_ready_boost), sinon la réservation l'épuiserait.
    if RESERVED_LABEL in {label.casefold() for label in labels_of(labels)}:
        return Decision()
    # Un `--dry-run` n'ouvre rien : il ne compte pas pour la pause.
    if "--dry-run" in create.options:
        return _pause_or_count(head, plan, counted, count=False)
    return _pause_or_count(head, plan, counted, count=True)


def _pause_or_count(
    head: str | None, plan: Plan, counted: list[str], *, count: bool
) -> Decision:
    """La pause du plan (`plan.pause` PR) : refus au-delà, sinon la PR à compter.

    Une PR déjà comptée (relance de la même commande) ne compte pas deux fois
    et ne déclenche pas la pause.
    """
    if head is None or head in counted:
        return Decision()
    if len(counted) >= plan.pause:
        pause = (
            f"{plan.pause} PR ouvertes d'affilée en mode boosté depuis sa "
            "validation : arrête-toi ici et demande à l'utilisateur s'il veut "
            "continuer. Pour continuer, il renvoie seul le message "
            f"« mode boosté : go {plan.name} »."
        )
        return Decision(deny=[pause])
    return Decision(pr_to_count=head if count else None)


def check_pr_ready_boost(
    edit: PrEdit, plan: Plan, counted: list[str], followups: Path
) -> Decision:
    """En mode boosté : passage d'une PR réservée en « prête à relire »
    (`gh pr edit <n> --remove-label en-preparation`), compté pour la pause.

    La branche de la PR est celle que le suivi des PR de ce poste a notée à
    son ouverture (pr_followup.py). Une PR hors du plan est laissée à la règle
    d'accord habituelle.
    """
    if edit.number is None:
        return Decision(
            deny=[
                (
                    "Passage en « prête à relire » refusé en mode boosté : nomme le "
                    f"numéro de la PR (gh pr edit <n> --remove-label {RESERVED_LABEL})."
                    f" {STOP_CHAIN}"
                )
            ]
        )
    branch = find_followup(followups, edit.number)
    if branch is None:
        return Decision(
            deny=[
                (
                    f"Passage de la PR #{edit.number} en « prête à relire » refusé en "
                    "mode boosté : le suivi des PR de ce poste ne la connaît pas, "
                    "donc la pause des PR ne peut pas la compter. "
                    f"{STOP_CHAIN}"
                )
            ]
        )
    if plan.base_of(branch) is None:
        return Decision()
    return _pause_or_count(branch, plan, counted, count=True)


# --- Décision -----------------------------------------------------------------------


def decide(
    tool_name: str,
    tool_input: dict[str, Any],
    cwd: Path,
    state: State | None,
    followups: Path,
) -> Decision:
    """Décision sur un appel d'outil.

    `followups` : fichier d'état de la suite des PR (pr_followup.py) ; l'envoi
    d'une branche dont la suite n'est pas finie est refusé dans tous les modes.
    """
    decision = Decision()
    if tool_name == AUTO_MERGE_TOOL:
        if tool_input.get("enabled") is not False:
            decision.deny.append(
                "Fusion automatique refusée (CLAUDE.md, « Interdits ») : la "
                "fusion se décide après la relecture humaine."
            )
        return decision
    command = tool_input.get("command")
    dialects = SHELL_TOOLS.get(tool_name)
    if dialects is None or not isinstance(command, str):
        return decision
    if not TRIGGER.search(command):
        return decision

    # Ce que fait la commande, lue par chaque shell possible.
    directory = command_directory(tool_name, tool_input, cwd)
    action = read_command(command, dialects, directory)
    if action is Reading.MERGE:
        decision.deny.append(MERGE_REFUSAL)
    elif action is Reading.UNREADABLE:
        decision.deny.append(_stopping(UNREADABLE, state))
    elif action is Reading.NOT_SIMPLE:
        decision.deny.append(_stopping(NOT_SIMPLE, state))
    elif action is Reading.NOTHING and state is not None:
        decision.merge(check_ready_command(command, dialects, state, followups))
    if isinstance(action, Reading):
        return decision

    targets = destinations(action) if isinstance(action, Push) else []
    if isinstance(action, Push):
        decision.merge(check_push_always(action, targets, state))
        if control_enabled("suite_pr"):
            decision.merge(check_push_followup(action, targets, followups, state))
    # Le plan n'est relu qu'ici, quand la commande envoie vraiment quelque chose.
    match mode_of(state), action:
        case Normal(), Push():
            decision.merge(check_boost_branch_in_normal_mode(targets, "l'envoi"))
        case Normal(), PrCreate():
            head = head_of(action)
            if head is None:
                decision.ask.append(UNREADABLE_HEAD)
            decision.merge(
                check_boost_branch_in_normal_mode([head], "l'ouverture de sa PR")
            )
        case Suspended(reason), _:
            decision.deny.append(_suspended(reason))
        case Boosted(plan), Push():
            decision.merge(check_push_boost(action, plan))
        case Boosted(plan, boosted_state), PrCreate():
            decision.merge(check_pr_create_boost(action, plan, boosted_state.opened))
    return decision


def check_ready_command(
    command: str,
    dialects: tuple[Dialect, ...],
    state: State,
    followups: Path,
) -> Decision:
    """Avec un mode boosté validé : un `gh pr edit` qui retire l'étiquette
    `en-preparation` compte pour la pause (check_pr_ready_boost). Une commande
    qui semble le faire sans que le lecteur sache la lire est refusée : sinon,
    elle passerait sans être comptée."""
    edit = read_pr_edit(command, dialects)
    if edit is None:
        # GitHub ignore la casse des étiquettes. Hors d'un `gh pr edit` lisible
        # (`gh issue edit`, `gh api`, commande composée), un retrait ne serait
        # pas compté : refus. Seules les lectures (`gh pr list`, `gh pr view`)
        # passent.
        lowered = command.casefold()
        reading = lowered.startswith(("gh pr list", "gh pr view"))
        if RESERVED_LABEL in lowered and not reading:
            return Decision(deny=[_stopping(NOT_SIMPLE, state)])
        return Decision()
    removed = {label.casefold() for label in labels_of(edit.removed_labels)}
    if RESERVED_LABEL not in removed:
        return Decision()
    match mode_of(state):
        case Suspended(reason):
            return Decision(deny=[_suspended(reason)])
        case Boosted(plan, boosted_state):
            return check_pr_ready_boost(edit, plan, boosted_state.opened, followups)
    return Decision()


def _stopping(reason: str, state: State | None) -> str:
    """Avec un mode boosté validé (actif ou suspendu), tout refus arrête la
    chaîne ; inutile de relire le plan pour le savoir."""
    return reason if state is None else f"{reason} {STOP_CHAIN}"


def _suspended(reason: str) -> str:
    return (
        f"Mode boosté suspendu : {reason}. Envois et ouvertures de PR refusés tant "
        "que l'utilisateur n'a pas revalidé le plan (« mode boosté : go <nom> ») "
        f"ou arrêté le mode (« mode boosté : stop »). {STOP_CHAIN}"
    )


def tool_output(decision: Decision) -> dict[str, Any] | None:
    """Sortie JSON de PreToolUse : refus d'abord, puis confirmation, sinon rien."""
    if decision.deny:
        choice, reasons = "deny", decision.deny
    elif decision.ask:
        choice, reasons = "ask", decision.ask
    else:
        return None
    unique = list(dict.fromkeys(reasons))
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": choice,
            "permissionDecisionReason": " ".join(unique),
        }
    }


# --- Activation ----------------------------------------------------------------------


def without_leading_reminders(prompt: str) -> str:
    """Le message sans les rappels de l'application placés en tête.

    L'application de bureau ajoute parfois, avant le texte de l'utilisateur, des
    blocs `<system-reminder>…</system-reminder>` (sessions liées, par exemple), et
    Claude Code donne au hook le texte de tous les blocs, joints par un retour à
    la ligne (constaté, docs/journal-des-problemes.md). Seuls des
    rappels complets, en tête, sont retirés : un rappel non fermé reste, et le
    message ne vaut alors pas la phrase. Une boucle qui avance dans le texte,
    sans le recopier, plutôt qu'une expression régulière qui reviendrait en
    arrière : un long message ne coûte qu'une lecture.
    """
    text = prompt.strip()
    start = 0
    while text.startswith(REMINDER_OPEN, start):
        end = text.find(REMINDER_CLOSE, start)
        if end < 0:
            break
        after = end + len(REMINDER_CLOSE)
        spaces = SPACES.match(text, after)  # `\s*` correspond toujours
        start = spaces.end() if spaces else after
    return text[start:]


def on_prompt(payload: dict[str, Any], state_path: Path) -> dict[str, Any] | None:
    """Active ou arrête le mode boosté si le message entier le demande (après
    les rappels de l'application)."""
    prompt = payload.get("prompt")
    if not isinstance(prompt, str):
        return None
    enabled = control_enabled("mode_booste")
    text = without_leading_reminders(unicodedata.normalize("NFC", prompt))
    if len(text) > 200:
        return None
    if STOP.fullmatch(text):
        # Lu avant l'interrupteur : mode coupé, l'arrêt clôt encore une chaîne
        # validée avant la coupure, qui reste sinon suspendue (mode_of). Sans
        # état, il reste sans effet, comme les autres phrases.
        if not enabled and not state_path.is_file():
            return None
        state_path.unlink(missing_ok=True)
        return _prompt_output(
            "Mode boosté arrêté pour cette conversation : chaque envoi et chaque "
            "ouverture de PR redemandent l'accord de l'utilisateur."
        )
    match = ACTIVATE.fullmatch(text)
    if match is None or not enabled:
        return None
    name = match["plan"]
    cwd = payload.get("cwd")
    root = repository_root(Path(cwd)) if isinstance(cwd, str) and cwd else None
    try:
        if root is None:
            raise PlanError("dossier de travail hors d'un dépôt Git")
        plan = read_plan((root / PLAN_DIR / f"{name}.md").resolve(), name)
    except PlanError as error:
        state_path.unlink(missing_ok=True)  # une validation ratée annule la précédente
        return _prompt_output(
            f"Mode boosté refusé : {error}. Il n'est pas actif : rien ne sera "
            "envoyé sans l'accord de l'utilisateur."
        )
    now = datetime.now(UTC).isoformat(timespec="seconds")
    save_state(state_path, State(name, str(plan.path), plan.digest, now))
    branches = ", ".join(pr.branch for pr in plan.prs)
    return _prompt_output(
        f"Mode boosté activé pour cette conversation, plan « {name} » "
        f"({len(plan.prs)} PR : {branches}). Pause et confirmation toutes les "
        f"{plan.pause} PR ouvertes. Le plan ne doit plus changer : une "
        "modification suspend le mode boosté. Arrêt : « mode boosté : stop »."
    )


def _prompt_output(message: str) -> dict[str, Any]:
    return prompt_output(message, f"Hook push_guard ({GUIDE}) : {message}")


# Marqueurs des appels déjà pris en charge (hook_support.claim_call).
CALLS_DIR = "appels"


def run(stdin: TextIO, stdout: TextIO, state_dir: Path, followups: Path) -> None:
    """Lit l'entrée du hook et écrit la décision éventuelle.

    `followups` : fichier d'état de la suite des PR (pr_followup.py).
    """
    payload = json.load(stdin)
    if not isinstance(payload, dict):
        return
    path = state_path(state_dir, payload.get("session_id"))
    event = payload.get("hook_event_name")
    output: dict[str, Any] | None = None
    if event == "UserPromptSubmit":
        if path is not None:
            output = on_prompt(payload, path)
    elif event == "PreToolUse":
        # Second lancement pour la même commande (filtres `if` qui se
        # recouvrent) : le premier décide et écrit seul (hook_support).
        if not claim_call(state_dir / CALLS_DIR, "push_guard", payload):
            return
        # Mode boosté coupé par le dépôt : un état d'avant suspend la chaîne
        # (mode_of), il n'est pas ignoré.
        state = load_state(path) if path is not None else None
        tool_name = payload.get("tool_name")
        tool_input = payload.get("tool_input")
        cwd = payload.get("cwd")
        if isinstance(tool_name, str) and isinstance(tool_input, dict):
            directory = Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd()
            decision = decide(tool_name, tool_input, directory, state, followups)
            output = tool_output(decision)
            # Une PR acceptée (ni refus ni confirmation) compte pour la pause.
            counted = decision.pr_to_count
            if state is not None and path is not None and output is None and counted:
                state.opened.append(counted)
                save_state(path, state)
            # Un envoi accepté dont la suite est finie sort de l'état de la suite.
            if output is None:
                for branch in decision.followups_done:
                    finish(followups, branch)
    if output is not None:
        json.dump(output, stdout, ensure_ascii=False)


def _event_of(raw: str) -> object:
    """Événement de l'entrée du hook, ou None si elle est illisible."""
    try:
        payload = json.loads(raw)
    except ValueError:
        return None
    return payload.get("hook_event_name") if isinstance(payload, dict) else None


def main() -> int:
    """Point d'entrée. PreToolUse : une erreur inattendue refuse la commande."""
    use_utf8_streams()
    raw = sys.stdin.read()
    try:
        run(io.StringIO(raw), sys.stdout, default_state_dir(), default_followup_path())
    except Exception as error:  # noqa: BLE001
        # Un garde-fou en panne ne laisse rien passer : pour une commande, refus
        # expliqué ; pour un message, sortie muette (jamais de message bloqué).
        # Règle ruff BLE001 (« exception trop large ») levée pour cette raison.
        if _event_of(raw) != "UserPromptSubmit":
            reason = (
                f"Garde-fou des envois en erreur ({type(error).__name__}) : "
                "commande refusée par prudence. Préviens l'utilisateur."
            )
            json.dump(
                tool_output(Decision(deny=[reason])), sys.stdout, ensure_ascii=False
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
