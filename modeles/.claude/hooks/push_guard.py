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
  `CONFIRM_EVERY` PR ouvertes.

À chaque message (UserPromptSubmit), il active le mode boosté pour la
conversation quand le message entier est `mode boosté : go <nom>` et que le plan
`docs/plans-boost/<nom>.md` est lisible ; `mode boosté : stop` l'arrête. Le texte
du message n'est comparé qu'à ces deux phrases : rien n'en est gardé. L'état
retenu (plan, empreinte SHA-256 du fichier, PR ouvertes) est un petit fichier par
conversation, dans un dossier propre à l'utilisateur
(`~/.cache/projet-push-guard/`). Un plan modifié après sa validation
suspend le mode boosté : il faut le revalider.

Forme simple : une commande qui envoie vraiment une branche ou ouvre
une PR doit être l'envoi seul, sur une ligne simple (push_guard_shell.py) ;
sinon, refus dans tous les modes. Le garde-fou ne cherche plus les envois
dangereux un par un : chaque revue en trouvait de nouveaux.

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
    prompt_output,
    repository_root,
    safe_name,
    state_path,
    use_utf8_streams,
)
from push_guard_commands import (
    PrCreate,
    Push,
    Reading,
    active_branch,
    destinations,
    push_target,
    read_command,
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


REMOTE = "origin"


LABEL = "mode boosté"  # <à adapter : étiquette et phrases du mode boosté, si besoin>


# Interruption toutes les 5 PR ouvertes d'affilée, réglage du projet d'origine,
# à réévaluer à l'usage (docs/questions-ouvertes.md).
CONFIRM_EVERY = 5


SHA = re.compile(r"[0-9a-f]{7,40}")


# Phrases d'activation et d'arrêt : le message entier, et rien d'autre.
# <à adapter : phrases du mode boosté, si besoin ; les tests les écrivent en dur.> Un
# message qui la cite au milieu d'un texte (consigne recopiée, rapport d'une
# autre session) n'active rien. Majuscules et accent tolérés sur « mode boosté ».
ACTIVATE = re.compile(
    rf"(?i:mode\s+boost[ée]\s*:\s*go)\s+(?P<plan>{PLAN_NAME.pattern})"
)


STOP = re.compile(r"(?i:mode\s+boost[ée]\s*:\s*stop)")


# Outils dont la commande est analysée, et le shell qui la lit. Monitor et le
# terminal de l'application lancent aussi des commandes, sans dire dans quel
# shell : elles sont lues des deux façons. La fusion automatique a son outil.
TERMINAL_TOOL = "mcp__terminal__run_in_terminal"
SHELL_TOOLS: dict[str, tuple[Dialect, ...]] = {
    "Bash": ("bash",),
    "PowerShell": ("powershell",),
    "Monitor": ("bash", "powershell"),
    TERMINAL_TOOL: ("bash", "powershell"),
}


# Mots qui font lire la commande (les mêmes que les filtres `if` du réglage).
# `Merge` aussi : `gh api graphql` active la fusion automatique par la mutation
# `enablePullRequestAutoMerge` (revue de sécurité).
TRIGGER = re.compile(r"push|[Mm]erge|\bpr\b")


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


BOOST_PUSH_FORM = (
    "git push [-u] [--force-with-lease=<branche>:<commit>] origin <branche du plan>"
)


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
    """

    deny: list[str] = field(default_factory=list)
    ask: list[str] = field(default_factory=list)
    pr_to_count: str | None = None

    def merge(self, other: Decision) -> None:
        self.deny.extend(other.deny)
        self.ask.extend(other.ask)
        self.pr_to_count = self.pr_to_count or other.pr_to_count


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


def mode_of(state: State | None) -> Mode:
    """Le mode de la conversation, d'après son état et le plan relu."""
    if state is None:
        return Normal()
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
        if name == "--force-with-lease":
            lease_branch, _, lease_sha = (value or "").partition(":")
            if lease_branch != branch or not SHA.fullmatch(lease_sha):
                problems.append(
                    "--force-with-lease doit nommer la branche envoyée et son "
                    "ancienne pointe (--force-with-lease=<branche>:<commit>)"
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


def head_of(create: PrCreate) -> str | None:
    """Branche de la PR : `--head`, sinon la branche active (None : illisible)."""
    heads = create.options.get("--head")
    return heads[-1] if heads else active_branch(create.directory)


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
    if head in counted:
        return Decision()  # relance de la même PR : ni pause ni second compte
    if len(counted) >= CONFIRM_EVERY:
        pause = (
            f"{CONFIRM_EVERY} PR ouvertes d'affilée en mode boosté depuis sa "
            "validation : arrête-toi ici et demande à l'utilisateur s'il veut "
            "continuer. Pour continuer, il renvoie seul le message "
            f"« mode boosté : go {plan.name} »."
        )
        return Decision(deny=[pause])
    # Un `--dry-run` n'ouvre rien : il ne compte pas pour la pause.
    return Decision(pr_to_count=None if "--dry-run" in create.options else head)


# --- Décision -----------------------------------------------------------------------


def command_directory(
    tool_name: str, tool_input: dict[str, Any], cwd: Path
) -> Path | None:
    """Dossier où la commande sera lancée, ou None si le garde-fou ne peut pas
    le savoir.

    Le terminal de l'application a son propre dossier, pas celui de la session :
    `cwd` de l'outil pour un nouvel onglet ; pour un onglet réutilisé
    (`tab_id`), celui où ses commandes précédentes l'ont laissé, inconnu d'ici.
    Seul un `cwd` écrit en chemin complet est cru : l'application complète
    elle-même les autres (`~`, chemin relatif, absent).
    """
    if tool_name != TERMINAL_TOOL:
        return cwd
    start = tool_input.get("cwd")
    if tool_input.get("tab_id") is not None or not isinstance(start, str):
        return None
    return Path(start) if Path(start).is_absolute() else None


def decide(
    tool_name: str, tool_input: dict[str, Any], cwd: Path, state: State | None
) -> Decision:
    """Décision sur un appel d'outil."""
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
    if isinstance(action, Reading):
        return decision

    targets = destinations(action) if isinstance(action, Push) else []
    if isinstance(action, Push):
        decision.merge(check_push_always(action, targets, state))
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


def on_prompt(payload: dict[str, Any], state_path: Path) -> dict[str, Any] | None:
    """Active ou arrête le mode boosté si le message entier le demande."""
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or len(prompt) > 200:
        return None
    text = unicodedata.normalize("NFC", prompt).strip()
    if STOP.fullmatch(text):
        state_path.unlink(missing_ok=True)
        return _prompt_output(
            "Mode boosté arrêté pour cette conversation : chaque envoi et chaque "
            "ouverture de PR redemandent l'accord de l'utilisateur."
        )
    match = ACTIVATE.fullmatch(text)
    if match is None:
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
        f"{CONFIRM_EVERY} PR ouvertes. Le plan ne doit plus changer : une "
        "modification suspend le mode boosté. Arrêt : « mode boosté : stop »."
    )


def _prompt_output(message: str) -> dict[str, Any]:
    return prompt_output(message, f"Hook push_guard ({GUIDE}) : {message}")


def run(stdin: TextIO, stdout: TextIO, state_dir: Path) -> None:
    """Lit l'entrée du hook et écrit la décision éventuelle."""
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
        state = load_state(path) if path is not None else None
        tool_name = payload.get("tool_name")
        tool_input = payload.get("tool_input")
        cwd = payload.get("cwd")
        if isinstance(tool_name, str) and isinstance(tool_input, dict):
            directory = Path(cwd) if isinstance(cwd, str) and cwd else Path.cwd()
            decision = decide(tool_name, tool_input, directory, state)
            output = tool_output(decision)
            # Une PR acceptée (ni refus ni confirmation) compte pour la pause.
            counted = decision.pr_to_count
            if state is not None and path is not None and output is None and counted:
                state.opened.append(counted)
                save_state(path, state)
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
        run(io.StringIO(raw), sys.stdout, default_state_dir())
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
