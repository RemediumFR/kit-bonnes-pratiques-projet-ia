"""Avertissement « une conversation par sujet » et rappel du comptage des jetons
(hook UserPromptSubmit de Claude Code).

La règle « Une conversation par sujet » (docs/guide-prompting.md) n'a
pas été tenue dans le projet d'origine : un audit des jetons y a trouvé une
conversation qui couvrait de nombreuses branches. `CLAUDE.md` demande alors un contrôle automatique plutôt qu'une phrase
de plus. Ce script en est un, qui avertit sans jamais bloquer :

- quand la branche Git active n'est plus celle du début de la conversation, une
  fois par changement ;
- quand le contexte de la conversation franchit un palier (200 000 jetons par
  défaut, puis 400 000, 600 000…), une fois par palier.

Il rappelle aussi, une fois par conversation, de compter les jetons Claude Code
(décision, docs/outils.md, « Comptage des jetons Claude Code ») :
le comptage ne se lançait qu'à l'ouverture d'une PR, et 10 conversations sans PR
n'étaient dans aucun fichier. Le rappel s'affiche quand le dernier comptage
complet du poste a plus de 7 jours, ou quand les jetons n'ont jamais été comptés
sur ce poste. Il ne lit que le repère qu'écrit count_tokens.py (skill
`archiver-les-conversations`) : une date, aucun dossier de conversations.

Claude Code le lance avant chaque message de l'utilisateur, et lui passe en JSON
l'identifiant de la session, le chemin du fichier de conversation et le dossier
de travail. Le script ne lit que des métadonnées : la branche (champ `gitBranch`)
et les compteurs de jetons (bloc `usage`), jamais le texte des messages. Il
n'envoie rien à l'extérieur. Il garde, dans un dossier propre à l'utilisateur
(`~/.cache/projet-conversation-guard/`, `projet` étant le préfixe du dépôt,
`.claude/kit.toml`), un petit fichier d'état par
conversation pour ne pas répéter un avertissement.

Ne jamais bloquer : pour ce hook, seul le code de sortie 2 bloque le message
(documentation de Claude Code, « Hooks reference »). Le script sort toujours avec
0 ; toute erreur le rend muet. uv et Python, eux, sortent avec 2 si le script ou
Python 3.12 manque : la commande de `.claude/settings.json` finit donc par
`|| exit 1` (erreur affichée, message non bloqué ; revue de sécurité).

Seuil personnel : variable d'environnement PROJET_CONTEXT_THRESHOLD (nombre
de jetons ; 0 coupe l'avertissement de seuil), à mettre dans la rubrique `env`
de son `.claude/settings.local.json`. Décision : docs/outils.md, « Avertissement
une conversation par sujet ».
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, TextIO

# Les hooks sont lancés avec `python -I`, qui n'ajoute pas le dossier du script au
# chemin d'import : il est ajouté ici, pour trouver le module commun aux hooks,
# versionné avec ce script (aucune variable d'environnement n'est lue).
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Import placé après l'ajout du dossier au chemin : seule façon de trouver le
# module voisin sous `python -I` (ruff l'accepte après `sys.path.insert`).
from hook_support import (
    control_enabled,
    current_branch,
    kit_name,
    load_kit_settings,
    prompt_output,
    read_state,
    safe_name,
    state_path,
    use_utf8_streams,
    user_state_dir,
    write_state,
)

DEFAULT_THRESHOLD = 200_000
# Noms du kit ; le préfixe du dépôt (`.claude/kit.toml`) s'y applique à l'usage
# (hook_support.kit_name).
THRESHOLD_VARIABLE = "PROJET_CONTEXT_THRESHOLD"

# La branche du début figure dès les premières lignes du fichier de conversation
# (3e ligne dans les conversations du projet d'origine).
HEAD_LINES = 50

# Le fichier de conversation peut dépasser 20 Mo : on le lit depuis la fin, par
# morceaux de plus en plus grands, jusqu'au dernier compteur de jetons.
FIRST_TAIL_BYTES = 256 * 1024

# Branches créées par l'application de bureau pour ses worktrees. `CLAUDE.md`
# impose feat/, fix/, chore/ ou docs/ : quitter une branche claude/ pour sa vraie
# branche est le premier pas attendu, pas un nouveau sujet.
PLACEHOLDER_PREFIX = "claude/"

# Un nom de branche est recopié dans le message destiné à Claude : il passe par
# `safe_name` du module commun (caractères ordinaires, longueur bornée).

# Branche relue dans le fichier d'état : au-delà, l'état est jugé trafiqué.
MAX_STATE_BRANCH_LENGTH = 255

GUIDE = "docs/guide-prompting.md, « Une conversation par sujet »"
GRID = "docs/guide-prompting.md, « Résumer ou repartir »"
# Ligne ajoutée quand un palier de contexte est franchi (grille « Résumer ou repartir »).
CONTEXT_ADVICE = (
    "Même sujet, au milieu d'une étape : continuer, ou /compact puis relire le "
    "skill en cours. Sujet terminé ou nouveau : commiter, puis nouvelle "
    f"conversation ({GRID})."
)

# Repère du dernier comptage complet des jetons, écrit par count_tokens.py (même
# emplacement dans le skill, qui ne peut pas être importé d'ici ; un test de
# chaque côté fixe ce chemin).
COUNT_MARKER = Path(".cache") / "projet-comptage-jetons" / "dernier-comptage.json"
# Le comptage se fait à chaque PR, et au moins une fois par semaine (valeur du
# kit ; `seuils.comptage_jours` de kit.toml la change).
COUNT_MAX_AGE = timedelta(days=7)
# Le repère tient en une cinquantaine d'octets : au-delà de cette taille, ce
# n'est pas lui, et il n'est pas lu plus loin (revue de sécurité).
MAX_MARKER_BYTES = 512
COUNT_SKILL = "skill archiver-les-conversations, section 5"


@dataclass
class State:
    """Ce que le script retient d'une conversation entre deux messages."""

    reference_branch: str | None = None
    warned_branch: str | None = None
    warned_level: int = 0
    # Le rappel du comptage des jetons a été vérifié pour cette conversation.
    count_checked: bool = False


def read_threshold(environ: Mapping[str, str]) -> int:
    """Seuil en jetons ; 0 coupe l'avertissement. La variable personnelle
    l'emporte ; absente ou illisible : `seuils.contexte_jetons` de kit.toml,
    sinon le défaut du kit."""
    settings = load_kit_settings()
    default = (
        settings.context_tokens
        if settings.found and not settings.errors
        else DEFAULT_THRESHOLD
    )
    raw = environ.get(kit_name(THRESHOLD_VARIABLE, settings), "").strip()
    if not raw:
        return default
    try:
        value = int(raw.replace("_", "").replace(" ", ""))
    except ValueError:
        return default
    return max(value, 0)


def first_branch(transcript: Path) -> str | None:
    """Branche du début de la conversation, d'après ses premières lignes."""
    with transcript.open(encoding="utf-8", errors="replace") as lines:
        for number, line in enumerate(lines):
            if number >= HEAD_LINES:
                break
            entry = _parse(line)
            branch = entry.get("gitBranch") if entry else None
            if isinstance(branch, str) and branch:
                return branch
    return None


def last_context_tokens(transcript: Path) -> int | None:
    """Taille du contexte de la dernière réponse de la conversation principale.

    Contexte = jetons d'entrée + lecture du cache + écriture du cache (définition
    de la barre d'état de Claude Code). Les réponses des sous-agents
    (`isSidechain`) ont leur propre contexte : elles sont ignorées.
    """
    size = transcript.stat().st_size
    chunk = FIRST_TAIL_BYTES
    while True:
        start = max(size - chunk, 0)
        with transcript.open("rb") as handle:
            handle.seek(start)
            data = handle.read()
        lines = data.split(b"\n")
        if start > 0:
            lines = lines[1:]  # première ligne coupée par le début du morceau
        for line in reversed(lines):
            tokens = _context_of(_parse(line.decode("utf-8", errors="replace")))
            if tokens is not None:
                return tokens
        if start == 0:
            return None
        chunk *= 4


def _context_of(entry: dict[str, Any] | None) -> int | None:
    """Contexte d'une réponse de la conversation principale, sinon None."""
    if not entry or entry.get("type") != "assistant" or entry.get("isSidechain"):
        return None
    message = entry.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(usage, dict):
        return None
    keys = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    values = [usage.get(key, 0) for key in keys]
    counts = [value for value in values if isinstance(value, int) and value >= 0]
    return sum(counts) if len(counts) == len(keys) else None


def _parse(line: str) -> dict[str, Any] | None:
    """Une ligne JSON du fichier de conversation, ou None si elle est illisible."""
    try:
        entry = json.loads(line)
    except ValueError:
        return None
    return entry if isinstance(entry, dict) else None


def load_state(path: Path) -> State:
    """État retenu pour la conversation ; un état illisible repart de zéro."""
    raw = read_state(path)
    if raw is None:
        return State()
    level = raw.get("warned_level")
    return State(
        reference_branch=_stored_branch(raw.get("reference_branch")),
        warned_branch=_stored_branch(raw.get("warned_branch")),
        warned_level=level if isinstance(level, int) and level >= 0 else 0,
        count_checked=raw.get("count_checked") is True,
    )


def _stored_branch(value: object) -> str | None:
    """Branche relue dans l'état ; une valeur invalide ou démesurée est oubliée."""
    if isinstance(value, str) and 0 < len(value) <= MAX_STATE_BRANCH_LENGTH:
        return value
    return None


def check_branch(state: State, start: str | None, current: str | None) -> str | None:
    """Met l'état à jour ; rend le constat à signaler si la branche a changé."""
    if state.reference_branch is None:
        state.reference_branch = start or current
    reference = state.reference_branch
    if current is None or reference is None:
        return None
    if reference.startswith(PLACEHOLDER_PREFIX) and not current.startswith(
        PLACEHOLDER_PREFIX
    ):
        # Premier passage de la branche du worktree à la vraie branche du sujet.
        state.reference_branch = current
        state.warned_branch = None
        return None
    if current == reference:
        state.warned_branch = None  # retour au point de départ : on réarme
        return None
    if current == state.warned_branch:
        return None
    state.warned_branch = current
    return (
        f"la conversation a commencé sur la branche « {safe_name(reference)} » et se "
        f"poursuit sur « {safe_name(current)} »"
    )


def check_context(state: State, tokens: int | None, threshold: int) -> str | None:
    """Met l'état à jour ; rend le constat à signaler si un palier est franchi."""
    if tokens is None or threshold <= 0:
        return None
    level = tokens // threshold
    if level < state.warned_level:
        # Le contexte a baissé (/compact) : un nouveau franchissement comptera.
        state.warned_level = level
        return None
    if level == state.warned_level:
        return None
    state.warned_level = level
    return (
        f"le contexte de la conversation atteint {_thousands(tokens)} jetons "
        f"(palier de {_thousands(threshold)}) ; chaque réponse relit tout ce contexte"
    )


def _thousands(number: int) -> str:
    """12345678 → « 12 345 678 » (espace insécable fine, usage français)."""
    return f"{number:,}".replace(",", " ")


def check_count(state: State, marker: Path | None, now: datetime) -> str | None:
    """Met l'état à jour ; rend le rappel du comptage des jetons s'il est dû.

    Vérifié une seule fois par conversation, à son premier message. `marker` :
    repère du dernier comptage complet ; None, le rappel n'est pas vérifié.
    """
    if marker is None or state.count_checked:
        return None
    state.count_checked = True
    try:
        return due_count_reminder(marker, now)
    except (OSError, OverflowError, ValueError, RecursionError):
        # Repère illisible (droits, dossier à sa place), date que le poste ne
        # sait pas mettre à son heure (avant 1970 sous Windows), ou JSON trop
        # imbriqué : pas de rappel, les autres avertissements restent affichés.
        return None


def count_max_age() -> timedelta:
    """Âge au-delà duquel le comptage est rappelé : `seuils.comptage_jours` de
    kit.toml, sinon `COUNT_MAX_AGE`."""
    settings = load_kit_settings()
    if settings.count_days == COUNT_MAX_AGE.days:
        return COUNT_MAX_AGE
    return timedelta(days=settings.count_days)


def due_count_reminder(marker: Path, now: datetime) -> str | None:
    """Rappel du comptage des jetons, s'il est dû : jamais compté sur ce poste,
    ou dernier comptage complet vieux de plus de 7 jours.

    Sur l'âge seul, sans regarder les dossiers de conversations (relecture
    structurelle) : le rappel ne recopie qu'un nombre de jours et
    une date.
    """
    counted_at = _last_count(marker)
    if counted_at is None:
        return "les jetons Claude Code n'ont jamais été comptés sur ce poste"
    age = now - counted_at
    if age <= count_max_age():
        return None
    return (
        f"dernier comptage des jetons Claude Code il y a {age.days} jours "
        f"(le {counted_at.astimezone():%d/%m/%Y})"
    )


def _last_count(marker: Path) -> datetime | None:
    """Date du dernier comptage complet ; None si le repère est absent ou si son
    contenu n'est pas celui attendu : jamais compté. Un repère présent mais
    impossible à lire lève OSError : ce n'est pas « jamais compté »."""
    try:
        with marker.open("rb") as handle:
            content = handle.read(MAX_MARKER_BYTES + 1)
    except FileNotFoundError:
        return None
    if len(content) > MAX_MARKER_BYTES:
        return None
    try:
        raw = json.loads(content)
    except ValueError:
        # Ni du JSON, ni de l'UTF-8.
        return None
    if not isinstance(raw, dict):
        return None
    try:
        counted_at = datetime.fromisoformat(str(raw.get("counted_at")))
    except ValueError:
        return None
    # Une date sans fuseau horaire est refusée (`CLAUDE.md`).
    return counted_at if counted_at.tzinfo is not None else None


def build_output(
    findings: list[str],
    *,
    context_crossed: bool = False,
    count_reminder: str | None = None,
) -> dict[str, Any]:
    """Message pour l'humain (systemMessage) et consigne pour Claude.

    `findings` : constats sur le sujet de la conversation (branche, contexte).
    `context_crossed` : un palier de contexte vient d'être franchi ; le message
    ajoute alors la grille « résumer ou repartir ».
    `count_reminder` : rappel du comptage des jetons, s'il est dû.
    """
    human: list[str] = []
    model: list[str] = []
    if findings:
        facts = " ; ".join(findings)
        human.append(
            f"Avertissement : {facts}. Un nouveau sujet qui deviendra sa propre PR "
            f"s'ouvre de préférence dans une nouvelle conversation ({GUIDE})."
        )
        model.append(
            f"Avertissement automatique du hook conversation_guard : {facts}. "
            f"Selon {GUIDE}, propose à l'utilisateur, en une phrase et sans "
            "interrompre la tâche en cours, d'ouvrir une nouvelle conversation pour "
            "le prochain sujet, avec une demande de départ en trois parties (tâche, "
            "contexte, scénarios de vérification)."
        )
    if context_crossed:
        human.append(CONTEXT_ADVICE)
        model.append(
            "Le contexte a franchi un palier : applique la grille de "
            f"{GRID} (sujet, taille du contexte, travail non commité, besoin de "
            "l'historique, longue pause) et dis en une phrase l'option retenue "
            "(continuer, /compact ou nouvelle conversation) et pourquoi."
        )
    if count_reminder is not None:
        human.append(
            f"Rappel : {count_reminder}. Les compter au moins une fois par "
            f"semaine, dans la PR en cours ou une petite PR ({COUNT_SKILL})."
        )
        model.append(
            f"Rappel automatique du hook conversation_guard : {count_reminder}. "
            "Propose à l'utilisateur, en une phrase et sans interrompre la tâche "
            f"en cours, de compter les jetons ({COUNT_SKILL}) : dans la PR en "
            "cours, ou dans une petite PR « docs: compte les jetons de <Prénom> » "
            "en haut de la pile. Ne lance rien sans son accord."
        )
    return prompt_output(" ".join(human), " ".join(model))


def run(
    stdin: TextIO,
    stdout: TextIO,
    state_dir: Path,
    environ: Mapping[str, str],
    *,
    count_marker: Path | None = None,
    now: datetime | None = None,
) -> None:
    """Lit l'entrée du hook, met l'état à jour, écrit l'avertissement éventuel.

    `count_marker` : repère du dernier comptage des jetons (None : pas de rappel
    du comptage) ; `now` : l'heure du message, celle du poste par défaut.
    """
    payload = json.load(stdin)
    if not isinstance(payload, dict):
        return
    path = state_path(state_dir, payload.get("session_id"))
    if path is None:
        return
    cwd = payload.get("cwd")
    transcript_value = payload.get("transcript_path")
    transcript = Path(transcript_value) if isinstance(transcript_value, str) else None

    state = load_state(path)

    start: str | None = None
    tokens: int | None = None
    if transcript is not None and transcript.is_file():
        if state.reference_branch is None:
            start = first_branch(transcript)
        tokens = last_context_tokens(transcript)
    current = (
        current_branch(Path(cwd), timeout=3) if isinstance(cwd, str) and cwd else None
    )

    # Contrôles que le dépôt peut couper (kit.toml) : coupés, ils se taisent.
    findings: list[str] = []
    context_finding: str | None = None
    if control_enabled("une_conversation_par_sujet"):
        context_finding = check_context(state, tokens, read_threshold(environ))
        findings = [
            finding
            for finding in (check_branch(state, start, current), context_finding)
            if finding is not None
        ]
    if not control_enabled("rappel_comptage"):
        count_marker = None
    count_reminder = check_count(state, count_marker, now or datetime.now(UTC))
    write_state(path, asdict(state))
    if findings or count_reminder is not None:
        output = build_output(
            findings,
            context_crossed=context_finding is not None,
            count_reminder=count_reminder,
        )
        json.dump(output, stdout, ensure_ascii=False)


def default_state_dir() -> Path:
    """Dossier d'état, hors du dépôt, propre à l'utilisateur (module commun :
    jamais le dossier temporaire, partagé entre comptes)."""
    return user_state_dir(kit_name("projet-conversation-guard"))


def main() -> int:
    """Point d'entrée du hook : ne bloque jamais, quoi qu'il arrive."""
    use_utf8_streams()
    try:
        run(
            sys.stdin,
            sys.stdout,
            default_state_dir(),
            os.environ,
            count_marker=Path.home()
            / COUNT_MARKER.parent.parent
            / kit_name(COUNT_MARKER.parent.name)
            / COUNT_MARKER.name,
        )
    except Exception:  # noqa: BLE001
        # Un avertissement manqué vaut mieux qu'un message bloqué ou une erreur
        # affichée à chaque message : toute erreur rend le hook muet (règle ruff
        # BLE001, « exception trop large », levée ici pour cette raison).
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
